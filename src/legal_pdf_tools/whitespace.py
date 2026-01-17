"""Whitespace detection and analysis tools."""

from pathlib import Path


def check_margin_whitespace(
    path: str,
    margin_inches: float = 1.0,
    dpi: int = 72,
    threshold: int = 250
) -> dict:
    """Check PDF margins for content that might be cut off during printing.

    Converts each page to an image and checks if content exists within
    the specified margin area.

    Args:
        path: Path to the PDF file
        margin_inches: Margin size in inches to check
        dpi: Resolution for conversion (higher = more accurate but slower)
        threshold: Pixel brightness threshold (0-255). Pixels darker than
                  this are considered "content".

    Returns:
        Dict with margin check results per page
    """
    try:
        from pdf2image import convert_from_path
    except ImportError:
        return {
            "error": "pdf2image and/or Pillow not installed",
            "has_issues": None
        }

    # Convert PDF to images
    try:
        images = convert_from_path(path, dpi=dpi)
    except Exception as e:
        return {
            "error": f"Failed to convert PDF: {str(e)}",
            "has_issues": None
        }

    margin_pixels = int(margin_inches * dpi)
    results = []

    for page_num, img in enumerate(images, start=1):
        width, height = img.size
        gray = img.convert('L')  # Convert to grayscale
        pixels = gray.load()

        # Check each margin area
        margin_issues = {
            "top": False,
            "bottom": False,
            "left": False,
            "right": False
        }

        # Check top margin
        for y in range(min(margin_pixels, height)):
            for x in range(width):
                if pixels[x, y] < threshold:
                    margin_issues["top"] = True
                    break
            if margin_issues["top"]:
                break

        # Check bottom margin
        for y in range(max(0, height - margin_pixels), height):
            for x in range(width):
                if pixels[x, y] < threshold:
                    margin_issues["bottom"] = True
                    break
            if margin_issues["bottom"]:
                break

        # Check left margin
        for x in range(min(margin_pixels, width)):
            for y in range(height):
                if pixels[x, y] < threshold:
                    margin_issues["left"] = True
                    break
            if margin_issues["left"]:
                break

        # Check right margin
        for x in range(max(0, width - margin_pixels), width):
            for y in range(height):
                if pixels[x, y] < threshold:
                    margin_issues["right"] = True
                    break
            if margin_issues["right"]:
                break

        has_content_in_margins = any(margin_issues.values())
        results.append({
            "page": page_num,
            "has_content_in_margins": has_content_in_margins,
            "margin_issues": margin_issues
        })

    pages_with_issues = [r for r in results if r["has_content_in_margins"]]

    return {
        "path": str(Path(path).resolve()),
        "margin_checked_inches": margin_inches,
        "total_pages": len(images),
        "pages_with_margin_issues": len(pages_with_issues),
        "pages": results,
        "has_issues": len(pages_with_issues) > 0
    }


def check_page_number_whitespace(
    path: str,
    pages: list[int] | None = None,
    dpi: int = 72,
    threshold: int = 250
) -> dict:
    """Check if page number positions are clear on specified pages.

    Checks 6 standard page number positions (3 top, 3 bottom) to determine
    if they have clear whitespace for adding page numbers. Positions are
    within printable bounds of both Letter and A4 paper.

    Positions checked:
    - top-left, top-center, top-right (0.4" from top edge)
    - bottom-left, bottom-center, bottom-right (0.4" from bottom edge)

    Args:
        path: Path to the PDF file
        pages: List of 1-indexed page numbers to check. If None, checks all.
        dpi: Resolution for conversion
        threshold: Pixel brightness threshold (0-255). Pixels brighter than
                  this are considered "whitespace".

    Returns:
        Dict with clearance results per page and overall percentage
    """
    try:
        from pdf2image import convert_from_path
    except ImportError:
        return {
            "error": "pdf2image and/or Pillow not installed",
            "clear_percentage": None
        }

    try:
        images = convert_from_path(path, dpi=dpi)
    except Exception as e:
        return {
            "error": f"Failed to convert PDF: {str(e)}",
            "clear_percentage": None
        }

    # Page number check box dimensions (in inches)
    box_width_inches = 0.75
    box_height_inches = 0.25

    # Vertical positions (from page edge, in inches)
    # Slightly inside typical 0.5" margin, within printable area
    top_y_inches = 0.35
    bottom_y_offset_inches = 0.35  # From bottom edge

    # Horizontal positions (from left edge, in inches)
    # Left: 0.5" from edge, Right: 0.5" from edge, Center: calculated per page
    left_x_inches = 0.4

    box_w_px = int(box_width_inches * dpi)
    box_h_px = int(box_height_inches * dpi)

    # Determine which pages to check
    if pages is not None:
        page_indices = [(p, images[p - 1]) for p in pages if 0 < p <= len(images)]
    else:
        page_indices = list(enumerate(images, start=1))

    results = []
    total_clear = 0
    total_checked = 0

    for page_num, img in page_indices:
        width, height = img.size
        gray = img.convert('L')
        pixels = gray.load()

        # Calculate positions in pixels
        top_y = int(top_y_inches * dpi)
        bottom_y = height - int(bottom_y_offset_inches * dpi) - box_h_px
        left_x = int(left_x_inches * dpi)
        center_x = (width - box_w_px) // 2
        right_x = width - int(left_x_inches * dpi) - box_w_px

        positions = {
            "top-left": (left_x, top_y),
            "top-center": (center_x, top_y),
            "top-right": (right_x, top_y),
            "bottom-left": (left_x, bottom_y),
            "bottom-center": (center_x, bottom_y),
            "bottom-right": (right_x, bottom_y),
        }

        def is_region_clear(x, y, w, h):
            """Check if a rectangular region is clear (all whitespace)."""
            # Clamp to image bounds
            x1 = max(0, x)
            y1 = max(0, y)
            x2 = min(width, x + w)
            y2 = min(height, y + h)

            for py in range(y1, y2):
                for px in range(x1, x2):
                    if pixels[px, py] < threshold:
                        return False
            return True

        position_results = {}
        for pos_name, (x, y) in positions.items():
            is_clear = is_region_clear(x, y, box_w_px, box_h_px)
            position_results[pos_name] = is_clear
            total_checked += 1
            if is_clear:
                total_clear += 1

        # Summary for this page
        clear_count = sum(1 for v in position_results.values() if v)
        results.append({
            "page": page_num,
            "positions": position_results,
            "clear_count": clear_count,
            "all_clear": clear_count == 6
        })

    total_pages = len(results)

    # Calculate percentage clear for each position
    position_names = ["top-left", "top-center", "top-right",
                      "bottom-left", "bottom-center", "bottom-right"]
    position_percentages = {}
    for pos in position_names:
        clear_count = sum(1 for r in results if r["positions"][pos])
        position_percentages[pos] = round(clear_count / total_pages * 100, 1) if total_pages > 0 else 0

    overall_percentage = (total_clear / total_checked * 100) if total_checked > 0 else 0

    return {
        "path": str(Path(path).resolve()),
        "total_pages": total_pages,
        "position_percentages": position_percentages,
        "overall_clear_percentage": round(overall_percentage, 1),
        "pages": results
    }


def find_whitespace(
    path: str,
    min_size_inches: float = 1.0,
    page: int | None = None,
    dpi: int = 72,
    threshold: int = 250,
    prefer: str = "bottom-right"
) -> dict:
    """Find a clear square region in a PDF page suitable for stamps or signatures.

    Scans the page to find whitespace regions of at least the specified size.
    Returns the best candidate based on the prefer parameter.

    Args:
        path: Path to the PDF file
        min_size_inches: Minimum size of the square region in inches
        page: 1-indexed page number to search. If None, searches all pages.
        dpi: Resolution for conversion (higher = more accurate but slower)
        threshold: Pixel brightness threshold (0-255). Pixels brighter than
                  this are considered "whitespace".
        prefer: Preferred location - one of 'bottom-right', 'bottom-left',
               'top-right', 'top-left', 'bottom', 'top', 'any'

    Returns:
        Dict with found whitespace regions and their coordinates
    """
    try:
        from pdf2image import convert_from_path
    except ImportError:
        return {
            "error": "pdf2image and/or Pillow not installed",
            "found": False
        }

    # Convert PDF to images
    try:
        images = convert_from_path(path, dpi=dpi)
    except Exception as e:
        return {
            "error": f"Failed to convert PDF: {str(e)}",
            "found": False
        }

    min_size_pixels = int(min_size_inches * dpi)
    results = []

    # Determine which pages to search
    if page is not None:
        if page < 1 or page > len(images):
            return {
                "error": f"Page {page} out of range (1-{len(images)})",
                "found": False
            }
        pages_to_search = [(page, images[page - 1])]
    else:
        pages_to_search = list(enumerate(images, start=1))

    for page_num, img in pages_to_search:
        width, height = img.size
        gray = img.convert('L')
        pixels = gray.load()

        # Build a 2D array indicating if each pixel is whitespace
        # Use integral image for efficient sum queries
        integral = [[0] * (width + 1) for _ in range(height + 1)]

        for y in range(height):
            for x in range(width):
                is_white = 1 if pixels[x, y] >= threshold else 0
                integral[y + 1][x + 1] = (
                    is_white
                    + integral[y][x + 1]
                    + integral[y + 1][x]
                    - integral[y][x]
                )

        def region_is_clear(x1, y1, x2, y2):
            """Check if a rectangular region is entirely whitespace."""
            total = (
                integral[y2][x2]
                - integral[y1][x2]
                - integral[y2][x1]
                + integral[y1][x1]
            )
            expected = (x2 - x1) * (y2 - y1)
            return total == expected

        # Find all valid whitespace squares
        candidates = []
        step = max(1, min_size_pixels // 4)  # Step size for scanning

        for y in range(0, height - min_size_pixels + 1, step):
            for x in range(0, width - min_size_pixels + 1, step):
                if region_is_clear(x, y, x + min_size_pixels, y + min_size_pixels):
                    # Convert back to inches for output
                    candidates.append({
                        "x_inches": x / dpi,
                        "y_inches": y / dpi,
                        "size_inches": min_size_inches,
                        "x_pixels": x,
                        "y_pixels": y,
                        "size_pixels": min_size_pixels
                    })

        if candidates:
            # Score candidates based on preference
            def score_candidate(c):
                x, y = c["x_pixels"], c["y_pixels"]
                # Normalize to 0-1 range
                nx = x / max(1, width - min_size_pixels)
                ny = y / max(1, height - min_size_pixels)

                if prefer == "bottom-right":
                    return nx + ny  # Higher is better (bottom-right)
                elif prefer == "bottom-left":
                    return (1 - nx) + ny
                elif prefer == "top-right":
                    return nx + (1 - ny)
                elif prefer == "top-left":
                    return (1 - nx) + (1 - ny)
                elif prefer == "bottom":
                    return ny
                elif prefer == "top":
                    return 1 - ny
                else:  # "any"
                    return 0

            candidates.sort(key=score_candidate, reverse=True)
            best = candidates[0]

            results.append({
                "page": page_num,
                "found": True,
                "region": {
                    "x_inches": round(best["x_inches"], 2),
                    "y_inches": round(best["y_inches"], 2),
                    "size_inches": min_size_inches,
                },
                "candidates_found": len(candidates)
            })
        else:
            results.append({
                "page": page_num,
                "found": False,
                "candidates_found": 0
            })

    # Summary
    pages_with_whitespace = [r for r in results if r["found"]]

    return {
        "path": str(Path(path).resolve()),
        "min_size_inches": min_size_inches,
        "prefer": prefer,
        "total_pages_searched": len(results),
        "pages_with_whitespace": len(pages_with_whitespace),
        "found": len(pages_with_whitespace) > 0,
        "pages": results
    }
