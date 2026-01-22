"""FastMCP server exposing legal PDF tools."""

from fastmcp import FastMCP

from legal_pdf_tools import pdf_ops, watermark, validation, conversion, whitespace

mcp = FastMCP("Legal PDF Tools")


# =============================================================================
# PDF Operations
# =============================================================================

@mcp.tool()
def combine_pdfs(paths: list[str], output: str) -> str:
    """Merge multiple PDF files into a single PDF.

    Args:
        paths: List of PDF file paths to combine (in order)
        output: Output file path for the merged PDF

    Returns:
        Path to the created merged PDF
    """
    return pdf_ops.combine_pdfs(paths, output)


@mcp.tool()
def split_pdf(path: str, page_ranges: list[dict], output_dir: str) -> list[str]:
    """Split a PDF into multiple files by page ranges.

    Args:
        path: Path to the source PDF
        page_ranges: List of dicts with 'start', 'end', and 'filename' keys.
                    Pages are 1-indexed, inclusive on both ends.
                    Example: [{"start": 1, "end": 5, "filename": "part1.pdf"}]
        output_dir: Directory to save the split files

    Returns:
        List of paths to created PDF files
    """
    return pdf_ops.split_pdf(path, page_ranges, output_dir)


@mcp.tool()
def move_pages(path: str, page_order: list[int], output: str) -> str:
    """Reorder pages in a PDF.

    Args:
        path: Path to the source PDF
        page_order: New page order as list of 1-indexed page numbers.
                   Example: [3, 1, 2] moves page 3 to front, then pages 1 and 2.
        output: Output file path

    Returns:
        Path to the created PDF with reordered pages
    """
    return pdf_ops.move_pages(path, page_order, output)


@mcp.tool()
def extract_text(path: str, pages: list[int] | None = None) -> dict:
    """Extract text from PDF pages.

    Args:
        path: Path to the PDF file
        pages: Optional list of 1-indexed page numbers to extract.
               If not provided, extracts from all pages.

    Returns:
        Dict with 'total_pages' and 'pages' (list of {page_number, text})
    """
    return pdf_ops.extract_text(path, pages)


@mcp.tool()
def get_pdf_info(path: str) -> dict:
    """Get basic information about a PDF file.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with PDF metadata and page count
    """
    return pdf_ops.get_pdf_info(path)


# =============================================================================
# Watermark & Stamping
# =============================================================================

@mcp.tool()
def add_watermark(
    path: str,
    watermark_pdf: str,
    output: str,
    over: bool = False
) -> str:
    """Apply a watermark or stamp to all pages of a PDF.

    Args:
        path: Path to the source PDF
        watermark_pdf: Path to the watermark/stamp PDF (single page)
        output: Output file path
        over: If True, stamp goes over content. If False, watermark goes under.

    Returns:
        Path to the created PDF with watermark/stamp applied
    """
    return watermark.add_watermark(path, watermark_pdf, output, over)


@mcp.tool()
def add_page_numbers(
    path: str,
    output: str,
    format_str: str = "Page {n} of {total}",
    position: str = "bottom-center",
    font_size: int = 10,
    start_page: int = 1,
    skip_pages: list[int] | None = None
) -> str:
    """Add page numbers to a PDF.

    Args:
        path: Path to the source PDF
        output: Output file path
        format_str: Format string with {n} for page number and {total} for total
        position: One of 'bottom-left', 'bottom-center', 'bottom-right',
                 'top-left', 'top-center', 'top-right'
        font_size: Font size in points
        start_page: Page number to start counting from
        skip_pages: List of 1-indexed page numbers to skip numbering on

    Returns:
        Path to the created PDF with page numbers
    """
    return watermark.add_page_numbers(
        path, output, format_str, position,
        font_size=font_size, start_page=start_page, skip_pages=skip_pages
    )


@mcp.tool()
def create_text_watermark(
    text: str,
    output: str,
    font_size: int = 60,
    opacity: float = 0.3,
    angle: float = 45
) -> str:
    """Create a text watermark PDF for use with add_watermark.

    Args:
        text: Watermark text (e.g., "DRAFT", "CONFIDENTIAL")
        output: Output file path for the watermark PDF
        font_size: Font size in points
        opacity: Transparency (0-1, where 0 is invisible and 1 is solid)
        angle: Rotation angle in degrees

    Returns:
        Path to the created watermark PDF
    """
    return watermark.create_text_watermark(
        text, output, font_size=font_size, opacity=opacity, angle=angle
    )


# =============================================================================
# Validation Tools
# =============================================================================

@mcp.tool()
def check_bookmarks(path: str) -> dict:
    """Check PDF bookmarks/outline for validity.

    Reads the bookmark tree and validates that each bookmark points to
    a valid page within the document.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with bookmark tree, validation results, and has_issues flag
    """
    return validation.check_bookmarks(path)


@mcp.tool()
def check_links(path: str) -> dict:
    """Extract and validate links in a PDF.

    Finds all internal and external links and checks their validity.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with link information, counts, and has_issues flag
    """
    return validation.check_links(path)


@mcp.tool()
def check_margin_whitespace(
    path: str,
    margin_inches: float = 1.0
) -> dict:
    """Check PDF margins for content that might be cut off during printing.

    Converts each page to an image and checks if content exists within
    the specified margin area.

    Args:
        path: Path to the PDF file
        margin_inches: Margin size in inches to check (default 1.0)

    Returns:
        Dict with margin check results per page and has_issues flag
    """
    return whitespace.check_margin_whitespace(path, margin_inches)


@mcp.tool()
def check_page_number_whitespace(
    path: str,
    pages: list[int] | None = None
) -> dict:
    """Check if standard page number positions are clear.

    Checks 6 positions (3 top, 3 bottom) on each page to determine if
    there's room for page numbers. Positions are within printable bounds
    of Letter/A4 paper, slightly inside the typical margin area.

    Args:
        path: Path to the PDF file
        pages: List of 1-indexed page numbers to check. If not provided, checks all.

    Returns:
        Dict with per-page results and overall clear_percentage
    """
    return whitespace.check_page_number_whitespace(path, pages)


@mcp.tool()
def find_whitespace(
    path: str,
    min_width_inches: float = 1.0,
    min_height_inches: float | None = None,
    page: int | None = None,
    prefer: str = "bottom-right"
) -> dict:
    """Find a clear rectangular region in a PDF suitable for stamps or signatures.

    Scans pages to find whitespace regions of at least the specified size.

    Args:
        path: Path to the PDF file
        min_width_inches: Minimum width of the region in inches
        min_height_inches: Minimum height of the region in inches.
                          If not provided, uses min_width_inches (square region).
        page: 1-indexed page number to search. If not provided, searches all pages.
        prefer: Preferred location - one of 'bottom-right', 'bottom-left',
               'top-right', 'top-left', 'bottom', 'top', 'any'

    Returns:
        Dict with found whitespace regions and their coordinates (in inches)
    """
    return whitespace.find_whitespace(path, min_width_inches, min_height_inches, page, prefer=prefer)


@mcp.tool()
def find_largest_whitespace(
    path: str,
    page: int | None = None,
    min_width_inches: float = 0.5,
    min_height_inches: float = 0.5,
    top_n: int = 3,
    margin_top: float = 0.5,
    margin_bottom: float = 0.5,
    margin_left: float = 0.5,
    margin_right: float = 0.5
) -> dict:
    """Find the largest whitespace regions in a PDF, ranked by area.

    Scans pages to find the biggest clear areas suitable for stamps or signatures.
    Returns regions ranked from largest to smallest.

    Args:
        path: Path to the PDF file
        page: 1-indexed page number to search. If not provided, searches all pages.
        min_width_inches: Minimum width of regions to consider
        min_height_inches: Minimum height of regions to consider
        top_n: Number of largest regions to return per page (default 3)
        margin_top: Stay this far from top edge (default 0.5")
        margin_bottom: Stay this far from bottom edge (default 0.5")
        margin_left: Stay this far from left edge (default 0.5")
        margin_right: Stay this far from right edge (default 0.5")

    Returns:
        Dict with largest whitespace regions ranked by area
    """
    return whitespace.find_largest_whitespace(
        path, page, min_width_inches, min_height_inches, top_n,
        margin_top, margin_bottom, margin_left, margin_right
    )


@mcp.tool()
def identify_document_breaks(path: str) -> dict:
    """Identify potential document breaks within a combined PDF.

    Uses heuristics to detect where one document ends and another begins,
    such as "Page 1" markers, legal document headers, exhibit markers, etc.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with detected break points and confidence scores
    """
    return validation.identify_document_breaks(path)


@mcp.tool()
def check_citations(path: str) -> dict:
    """Extract and identify legal citations in a PDF.

    Extracts citations using common legal citation formats (Bluebook style)
    including case citations, USC/CFR references, and cross-references.

    Note: Citation validation against legal databases is not yet implemented.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with extracted citations and their types/locations
    """
    return validation.check_citations(path)


# =============================================================================
# Document Conversion
# =============================================================================

@mcp.tool()
def convert_word_to_pdf(docx_path: str, output: str | None = None) -> str:
    """Convert a Word document (.docx) to PDF.

    Uses platform-specific conversion:
    - Windows/Mac: docx2pdf library (requires MS Word installed)
    - Linux: LibreOffice command line

    Args:
        docx_path: Path to the Word document
        output: Optional output path. If not provided, uses same name with .pdf extension.

    Returns:
        Path to the created PDF file
    """
    return conversion.convert_word_to_pdf(docx_path, output)


@mcp.tool()
def convert_image_to_pdf(
    image_path: str,
    output: str | None = None,
    page_size: str = "letter"
) -> str:
    """Convert an image file to PDF.

    Supports common image formats: JPEG, PNG, TIFF, BMP, GIF.
    Multi-page TIFFs are converted to multi-page PDFs.

    Args:
        image_path: Path to the image file
        output: Optional output path. If not provided, uses same name with .pdf extension.
        page_size: Page size - 'letter' (8.5x11") or 'a4'

    Returns:
        Path to the created PDF file
    """
    return conversion.convert_image_to_pdf(image_path, output, page_size)


@mcp.tool()
def convert_email_to_pdf(
    email_path: str,
    output: str | None = None,
    include_headers: bool = True
) -> str:
    """Convert an email file (.eml or .msg) to PDF.

    Extracts email content and formats it as a PDF document with headers.
    Attachments are listed but not embedded (they should be separate exhibits).

    Args:
        email_path: Path to the email file (.eml or .msg)
        output: Optional output path. If not provided, uses same name with .pdf extension.
        include_headers: If True, includes From, To, CC, Date, Subject headers

    Returns:
        Path to the created PDF file
    """
    return conversion.convert_email_to_pdf(email_path, output, include_headers)


@mcp.tool()
def get_conversion_info() -> dict:
    """Get information about available document conversion methods.

    Checks availability of:
    - Word to PDF (docx2pdf or LibreOffice)
    - Image to PDF (Pillow + reportlab)
    - Email to PDF (.eml built-in, .msg requires extract-msg)

    Returns:
        Dict with platform info and available conversion methods
    """
    return conversion.get_conversion_info()


# =============================================================================
# Entry point
# =============================================================================

def main():
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
