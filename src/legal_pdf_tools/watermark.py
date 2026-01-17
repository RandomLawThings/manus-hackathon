"""Watermark, stamp, and page numbering operations."""

import io
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch


def add_watermark(
    path: str,
    watermark_pdf: str,
    output: str,
    over: bool = False
) -> str:
    """Merge watermark/stamp onto all pages of a PDF.

    Args:
        path: Path to the source PDF
        watermark_pdf: Path to the watermark/stamp PDF (single page)
        output: Output file path
        over: If True, stamp goes over content. If False, watermark goes under.

    Returns:
        Path to the created PDF with watermark/stamp applied
    """
    reader = PdfReader(path)
    watermark_reader = PdfReader(watermark_pdf)
    watermark_page = watermark_reader.pages[0]

    writer = PdfWriter()

    for page in reader.pages:
        if over:
            # Stamp: content goes over the original page
            page.merge_page(watermark_page, over=True)
        else:
            # Watermark: content goes under the original page
            page.merge_page(watermark_page, over=False)
        writer.add_page(page)

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        writer.write(f)

    return str(output_path.resolve())


def create_page_number_overlay(
    page_count: int,
    page_size: tuple[float, float],
    format_str: str = "Page {n} of {total}",
    position: str = "bottom-center",
    font_name: str = "Helvetica",
    font_size: int = 10,
    margin: float = 0.5
) -> bytes:
    """Create a PDF with page numbers for overlay.

    Args:
        page_count: Number of pages to generate
        page_size: Page dimensions (width, height) in points
        format_str: Format string with {n} for page number and {total} for total
        position: One of 'bottom-left', 'bottom-center', 'bottom-right',
                 'top-left', 'top-center', 'top-right'
        font_name: Font to use for page numbers
        font_size: Font size in points
        margin: Margin from edge in inches

    Returns:
        PDF bytes containing page number overlay
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=page_size)
    width, height = page_size
    margin_pts = margin * inch

    for page_num in range(1, page_count + 1):
        text = format_str.format(n=page_num, total=page_count)

        c.setFont(font_name, font_size)
        text_width = c.stringWidth(text, font_name, font_size)

        # Calculate position
        if "left" in position:
            x = margin_pts
        elif "right" in position:
            x = width - margin_pts - text_width
        else:  # center
            x = (width - text_width) / 2

        if "top" in position:
            y = height - margin_pts - font_size
        else:  # bottom
            y = margin_pts

        c.drawString(x, y, text)
        c.showPage()

    c.save()
    buffer.seek(0)
    return buffer.read()


def add_page_numbers(
    path: str,
    output: str,
    format_str: str = "Page {n} of {total}",
    position: str = "bottom-center",
    font_name: str = "Helvetica",
    font_size: int = 10,
    margin: float = 0.5,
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
        font_name: Font for page numbers
        font_size: Font size in points
        margin: Margin from edge in inches
        start_page: Page number to start counting from
        skip_pages: List of 1-indexed page numbers to skip numbering on

    Returns:
        Path to the created PDF with page numbers
    """
    reader = PdfReader(path)
    page_count = len(reader.pages)
    skip_set = set(skip_pages or [])

    # Get the page size from the first page
    first_page = reader.pages[0]
    media_box = first_page.mediabox
    page_size = (float(media_box.width), float(media_box.height))

    # Create overlay PDF
    overlay_bytes = create_page_number_overlay(
        page_count=page_count,
        page_size=page_size,
        format_str=format_str,
        position=position,
        font_name=font_name,
        font_size=font_size,
        margin=margin
    )

    overlay_reader = PdfReader(io.BytesIO(overlay_bytes))
    writer = PdfWriter()

    for i, page in enumerate(reader.pages):
        page_num = i + 1
        if page_num not in skip_set:
            # Merge the page number overlay on top
            page.merge_page(overlay_reader.pages[i], over=True)
        writer.add_page(page)

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        writer.write(f)

    return str(output_path.resolve())


def create_text_watermark(
    text: str,
    output: str,
    page_size: tuple[float, float] = letter,
    font_name: str = "Helvetica",
    font_size: int = 60,
    opacity: float = 0.3,
    angle: float = 45,
    color: tuple[float, float, float] = (0.5, 0.5, 0.5)
) -> str:
    """Create a text watermark PDF for use with add_watermark.

    Args:
        text: Watermark text
        output: Output file path
        page_size: Page dimensions (width, height) in points
        font_name: Font to use
        font_size: Font size in points
        opacity: Transparency (0-1)
        angle: Rotation angle in degrees
        color: RGB color tuple (0-1 for each component)

    Returns:
        Path to the created watermark PDF
    """
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    width, height = page_size
    c = canvas.Canvas(str(output_path), pagesize=page_size)

    c.setFillColorRGB(*color)
    c.setFillAlpha(opacity)
    c.setFont(font_name, font_size)

    # Rotate and position text at center
    c.saveState()
    c.translate(width / 2, height / 2)
    c.rotate(angle)

    text_width = c.stringWidth(text, font_name, font_size)
    c.drawString(-text_width / 2, 0, text)

    c.restoreState()
    c.save()

    return str(output_path.resolve())
