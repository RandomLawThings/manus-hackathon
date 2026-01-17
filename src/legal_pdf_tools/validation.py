"""PDF validation tools: bookmarks, links, whitespace checking."""

import re
from pathlib import Path
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject


def check_bookmarks(path: str) -> dict:
    """Read PDF bookmarks/outline and return the bookmark tree.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with bookmark tree structure and validation results
    """
    reader = PdfReader(path)
    total_pages = len(reader.pages)

    def process_outline(outline, level=0):
        """Recursively process outline items."""
        results = []

        for item in outline:
            if isinstance(item, list):
                # Nested bookmarks
                results.extend(process_outline(item, level + 1))
            else:
                # Bookmark destination
                title = item.title if hasattr(item, 'title') else str(item)
                page_num = None
                valid = False

                try:
                    if hasattr(item, 'page'):
                        # Get page number from destination
                        dest_page = item.page
                        if dest_page is not None:
                            page_num = reader.get_destination_page_number(item) + 1
                            valid = 1 <= page_num <= total_pages
                except Exception:
                    pass

                results.append({
                    "title": title,
                    "page": page_num,
                    "level": level,
                    "valid": valid
                })

        return results

    outline = reader.outline if reader.outline else []
    bookmarks = process_outline(outline)

    invalid_count = sum(1 for b in bookmarks if not b["valid"])

    return {
        "path": str(Path(path).resolve()),
        "total_pages": total_pages,
        "bookmark_count": len(bookmarks),
        "invalid_count": invalid_count,
        "bookmarks": bookmarks,
        "has_issues": invalid_count > 0
    }


def check_links(path: str) -> dict:
    """Extract and validate links in a PDF.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with link information and validation results
    """
    reader = PdfReader(path)
    total_pages = len(reader.pages)
    links = []

    for page_num, page in enumerate(reader.pages, start=1):
        annots = page.get("/Annots")
        if not annots:
            continue

        # Resolve indirect references if needed
        if hasattr(annots, 'get_object'):
            annots = annots.get_object()

        for annot in annots:
            if hasattr(annot, 'get_object'):
                annot = annot.get_object()

            if not isinstance(annot, DictionaryObject):
                continue

            subtype = annot.get("/Subtype")
            if str(subtype) != "/Link":
                continue

            link_info = {
                "page": page_num,
                "type": None,
                "target": None,
                "valid": None
            }

            # Check for URI (external link)
            action = annot.get("/A")
            if action:
                if hasattr(action, 'get_object'):
                    action = action.get_object()

                action_type = action.get("/S")
                if str(action_type) == "/URI":
                    uri = action.get("/URI")
                    link_info["type"] = "external"
                    link_info["target"] = str(uri) if uri else None
                    # Basic URL validation
                    link_info["valid"] = bool(uri and str(uri).startswith(("http://", "https://")))
                elif str(action_type) == "/GoTo":
                    dest = action.get("/D")
                    link_info["type"] = "internal"
                    link_info["target"] = str(dest) if dest else None
                    link_info["valid"] = True  # Would need more checks for named destinations

            # Check for direct destination
            dest = annot.get("/Dest")
            if dest and not link_info["type"]:
                link_info["type"] = "internal"
                if isinstance(dest, ArrayObject) and len(dest) > 0:
                    try:
                        # First element is typically the page reference
                        target_page = reader.get_destination_page_number(dest)
                        link_info["target"] = f"Page {target_page + 1}"
                        link_info["valid"] = 0 <= target_page < total_pages
                    except Exception:
                        link_info["target"] = str(dest)
                        link_info["valid"] = None
                else:
                    link_info["target"] = str(dest)
                    link_info["valid"] = None

            links.append(link_info)

    external_links = [l for l in links if l["type"] == "external"]
    internal_links = [l for l in links if l["type"] == "internal"]
    invalid_links = [l for l in links if l["valid"] is False]

    return {
        "path": str(Path(path).resolve()),
        "total_pages": total_pages,
        "total_links": len(links),
        "external_links": len(external_links),
        "internal_links": len(internal_links),
        "invalid_count": len(invalid_links),
        "links": links,
        "has_issues": len(invalid_links) > 0
    }


def check_whitespace(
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
        from PIL import Image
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


def identify_document_breaks(path: str) -> dict:
    """Identify potential document breaks within a combined PDF.

    Uses heuristics to detect where one document ends and another begins:
    - Page 1 markers
    - Title-like text at top of page
    - Significant formatting changes
    - Common document start patterns

    Args:
        path: Path to the PDF file

    Returns:
        Dict with identified break points and confidence scores
    """
    reader = PdfReader(path)
    total_pages = len(reader.pages)

    # Patterns that suggest a document start
    start_patterns = [
        r'^\s*page\s*1\s*(?:of|\/)?\s*\d*',  # "Page 1" or "Page 1 of X"
        r'^\s*-\s*1\s*-',  # "- 1 -" style page number
        r'(?:^|\n)\s*(?:IN\s+THE|UNITED\s+STATES|SUPERIOR\s+COURT|DISTRICT\s+COURT)',  # Legal document headers
        r'(?:^|\n)\s*(?:DECLARATION|AFFIDAVIT|MOTION|ORDER|COMPLAINT|ANSWER)',  # Legal document types
        r'(?:^|\n)\s*(?:EXHIBIT|APPENDIX)\s+[A-Z0-9]',  # Exhibit markers
        r'^\s*(?:CONTRACT|AGREEMENT|MEMORANDUM)',  # Contract starts
    ]

    breaks = []
    prev_text = ""

    for page_num in range(total_pages):
        page = reader.pages[page_num]
        text = page.extract_text() or ""
        text_lower = text.lower()

        confidence = 0.0
        reasons = []

        # Check for document start patterns
        for pattern in start_patterns:
            if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
                confidence += 0.3
                reasons.append(f"Matches pattern: {pattern[:30]}...")
                break

        # Check for "Page 1" specifically
        if re.search(r'\bpage\s+1\b', text_lower):
            confidence += 0.4
            reasons.append("Contains 'Page 1'")

        # First page is always a document start
        if page_num == 0:
            confidence = 1.0
            reasons = ["First page of PDF"]

        # Check for significant text length change
        if prev_text and len(text) > 0:
            text_ratio = len(text) / max(len(prev_text), 1)
            if text_ratio > 3 or text_ratio < 0.33:
                confidence += 0.1
                reasons.append("Significant length change from previous page")

        # Check for blank previous page (often separates documents)
        if page_num > 0 and len(prev_text.strip()) < 50:
            confidence += 0.2
            reasons.append("Previous page was nearly blank")

        if confidence >= 0.3 or page_num == 0:
            breaks.append({
                "page": page_num + 1,
                "confidence": min(confidence, 1.0),
                "reasons": reasons
            })

        prev_text = text

    return {
        "path": str(Path(path).resolve()),
        "total_pages": total_pages,
        "detected_breaks": len(breaks),
        "breaks": breaks
    }


def check_citations(path: str) -> dict:
    """Extract and identify legal citations in a PDF.

    Extracts citations using common legal citation formats (Bluebook style).
    Note: Validation against legal databases is not implemented - this only
    extracts and identifies citation patterns.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with extracted citations and their locations
    """
    reader = PdfReader(path)

    # Common legal citation patterns
    patterns = {
        "case_federal": r'\d+\s+F\.\s*(?:2d|3d|4th|Supp\.?\s*(?:2d|3d)?)\s+\d+',
        "case_us_reports": r'\d+\s+U\.S\.\s+\d+',
        "case_supreme_court": r'\d+\s+S\.\s*Ct\.\s+\d+',
        "case_state": r'\d+\s+[A-Z][a-z]+\.?\s*(?:2d|3d|4th)?\s+\d+',
        "statute_usc": r'\d+\s+U\.S\.C\.\s*\xa7?\s*\d+',
        "statute_cfr": r'\d+\s+C\.F\.R\.\s*\xa7?\s*\d+',
        "id_citation": r'\bId\.\s+at\s+\d+',
        "supra_citation": r'\b\w+,?\s+supra,?\s+at\s+\d+',
    }

    citations = []

    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        for cite_type, pattern in patterns.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                citations.append({
                    "citation": match.group(),
                    "type": cite_type,
                    "page": page_num,
                    "position": match.start(),
                    "status": "extracted"  # Would be "valid"/"invalid"/"unknown" with DB lookup
                })

    # Deduplicate citations while keeping first occurrence
    seen = set()
    unique_citations = []
    for cite in citations:
        cite_key = cite["citation"].lower().strip()
        if cite_key not in seen:
            seen.add(cite_key)
            unique_citations.append(cite)

    return {
        "path": str(Path(path).resolve()),
        "total_pages": len(reader.pages),
        "citation_count": len(citations),
        "unique_citations": len(unique_citations),
        "citations": unique_citations,
        "note": "Citation validation against legal databases not yet implemented"
    }
