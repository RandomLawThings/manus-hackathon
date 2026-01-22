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
    min_width_inches: float = 1.0,
    min_height_inches: float | None = None,
    page: int | None = None,
    dpi: int = 72,
    threshold: int = 250,
    prefer: str = "bottom-right"
) -> dict:
    """Find a clear rectangular region in a PDF page suitable for stamps or signatures.

    Scans the page to find whitespace regions of at least the specified size.
    Returns the best candidate based on the prefer parameter.

    Args:
        path: Path to the PDF file
        min_width_inches: Minimum width of the region in inches
        min_height_inches: Minimum height of the region in inches.
                          If None, uses min_width_inches (square region).
        page: 1-indexed page number to search. If None, searches all pages.
        dpi: Resolution for conversion (higher = more accurate but slower)
        threshold: Pixel brightness threshold (0-255). Pixels brighter than
                  this are considered "whitespace".
        prefer: Preferred location - one of 'bottom-right', 'bottom-left',
               'top-right', 'top-left', 'bottom', 'top', 'any'

    Returns:
        Dict with found whitespace regions and their coordinates
    """
    # If height not specified, use width (square)
    if min_height_inches is None:
        min_height_inches = min_width_inches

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

    min_width_pixels = int(min_width_inches * dpi)
    min_height_pixels = int(min_height_inches * dpi)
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

        # Find all valid whitespace rectangles
        candidates = []
        step_x = max(1, min_width_pixels // 4)  # Step size for scanning
        step_y = max(1, min_height_pixels // 4)

        for y in range(0, height - min_height_pixels + 1, step_y):
            for x in range(0, width - min_width_pixels + 1, step_x):
                if region_is_clear(x, y, x + min_width_pixels, y + min_height_pixels):
                    # Convert back to inches for output
                    candidates.append({
                        "x_inches": x / dpi,
                        "y_inches": y / dpi,
                        "width_inches": min_width_inches,
                        "height_inches": min_height_inches,
                        "x_pixels": x,
                        "y_pixels": y,
                        "width_pixels": min_width_pixels,
                        "height_pixels": min_height_pixels
                    })

        if candidates:
            # Score candidates based on preference
            def score_candidate(c):
                x, y = c["x_pixels"], c["y_pixels"]
                # Normalize to 0-1 range
                nx = x / max(1, width - min_width_pixels)
                ny = y / max(1, height - min_height_pixels)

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
                    "width_inches": min_width_inches,
                    "height_inches": min_height_inches,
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
        "min_width_inches": min_width_inches,
        "min_height_inches": min_height_inches,
        "prefer": prefer,
        "total_pages_searched": len(results),
        "pages_with_whitespace": len(pages_with_whitespace),
        "found": len(pages_with_whitespace) > 0,
        "pages": results
    }


def find_largest_whitespace(
    path: str,
    page: int | None = None,
    min_width_inches: float = 0.5,
    min_height_inches: float = 0.5,
    top_n: int = 3,
    margin_top: float = 0.5,
    margin_bottom: float = 0.5,
    margin_left: float = 0.5,
    margin_right: float = 0.5,
    dpi: int = 72,
    threshold: int = 250
) -> dict:
    """Find the largest whitespace regions in a PDF page.

    Scans the page to find whitespace regions, ranked by area (largest first).
    Useful for finding the best spots for stamps or signatures.

    Args:
        path: Path to the PDF file
        page: 1-indexed page number to search. If None, searches all pages.
        min_width_inches: Minimum width of regions to consider
        min_height_inches: Minimum height of regions to consider
        top_n: Number of largest regions to return per page
        margin_top: Stay this far from top edge (default 0.5")
        margin_bottom: Stay this far from bottom edge (default 0.5")
        margin_left: Stay this far from left edge (default 0.5")
        margin_right: Stay this far from right edge (default 0.5")
        dpi: Resolution for conversion (higher = more accurate but slower)
        threshold: Pixel brightness threshold (0-255). Pixels brighter than
                  this are considered "whitespace".

    Returns:
        Dict with largest whitespace regions ranked by area
    """
    try:
        from pdf2image import convert_from_path
    except ImportError:
        return {
            "error": "pdf2image and/or Pillow not installed",
            "found": False
        }

    try:
        images = convert_from_path(path, dpi=dpi)
    except Exception as e:
        return {
            "error": f"Failed to convert PDF: {str(e)}",
            "found": False
        }

    min_width_px = int(min_width_inches * dpi)
    min_height_px = int(min_height_inches * dpi)
    margin_top_px = int(margin_top * dpi)
    margin_bottom_px = int(margin_bottom * dpi)
    margin_left_px = int(margin_left * dpi)
    margin_right_px = int(margin_right * dpi)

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

        # Define searchable area (within margins)
        search_x1 = margin_left_px
        search_y1 = margin_top_px
        search_x2 = width - margin_right_px
        search_y2 = height - margin_bottom_px

        if search_x2 <= search_x1 or search_y2 <= search_y1:
            results.append({
                "page": page_num,
                "error": "Page too small for specified margins",
                "regions": []
            })
            continue

        # Build integral image for efficient whitespace queries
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

        def find_max_rectangle_at(start_x, start_y):
            """Find the largest whitespace rectangle starting at (start_x, start_y)."""
            if pixels[start_x, start_y] < threshold:
                return None

            # Expand right first
            max_width = 0
            for x in range(start_x, search_x2):
                if pixels[x, start_y] >= threshold:
                    max_width = x - start_x + 1
                else:
                    break

            if max_width < min_width_px:
                return None

            # Now find how far down we can go while maintaining at least min_width
            best_rect = None
            best_area = 0

            current_width = max_width
            for y in range(start_y, search_y2):
                # Check how wide this row can be
                row_width = 0
                for x in range(start_x, min(start_x + current_width, search_x2)):
                    if pixels[x, y] >= threshold:
                        row_width = x - start_x + 1
                    else:
                        break

                if row_width < min_width_px:
                    break

                current_width = min(current_width, row_width)
                current_height = y - start_y + 1

                if current_height >= min_height_px:
                    area = current_width * current_height
                    if area > best_area:
                        best_area = area
                        best_rect = {
                            "x_px": start_x,
                            "y_px": start_y,
                            "width_px": current_width,
                            "height_px": current_height,
                            "area_px": area
                        }

            return best_rect

        # Scan for whitespace regions using a grid approach
        candidates = []
        step = max(min_width_px // 2, min_height_px // 2, 4)

        for y in range(search_y1, search_y2 - min_height_px + 1, step):
            for x in range(search_x1, search_x2 - min_width_px + 1, step):
                rect = find_max_rectangle_at(x, y)
                if rect:
                    candidates.append(rect)

        # Remove duplicates/overlapping by keeping largest unique regions
        # Sort by area descending
        candidates.sort(key=lambda r: r["area_px"], reverse=True)

        # Filter out significantly overlapping regions
        unique_regions = []
        for candidate in candidates:
            is_overlapping = False
            for existing in unique_regions:
                # Check if candidate overlaps significantly with existing
                overlap_x = max(0, min(candidate["x_px"] + candidate["width_px"],
                                       existing["x_px"] + existing["width_px"]) -
                               max(candidate["x_px"], existing["x_px"]))
                overlap_y = max(0, min(candidate["y_px"] + candidate["height_px"],
                                       existing["y_px"] + existing["height_px"]) -
                               max(candidate["y_px"], existing["y_px"]))
                overlap_area = overlap_x * overlap_y

                # If >50% overlap with existing, skip this candidate
                if overlap_area > 0.5 * candidate["area_px"]:
                    is_overlapping = True
                    break

            if not is_overlapping:
                unique_regions.append(candidate)

            if len(unique_regions) >= top_n:
                break

        # Convert to inches for output
        page_regions = []
        for i, r in enumerate(unique_regions[:top_n]):
            page_regions.append({
                "rank": i + 1,
                "x_inches": round(r["x_px"] / dpi, 2),
                "y_inches": round(r["y_px"] / dpi, 2),
                "width_inches": round(r["width_px"] / dpi, 2),
                "height_inches": round(r["height_px"] / dpi, 2),
                "area_sq_inches": round(r["area_px"] / (dpi * dpi), 2)
            })

        results.append({
            "page": page_num,
            "regions_found": len(page_regions),
            "regions": page_regions
        })

    return {
        "path": str(Path(path).resolve()),
        "min_width_inches": min_width_inches,
        "min_height_inches": min_height_inches,
        "margins": {
            "top": margin_top,
            "bottom": margin_bottom,
            "left": margin_left,
            "right": margin_right
        },
        "top_n": top_n,
        "total_pages_searched": len(results),
        "pages": results
    }
