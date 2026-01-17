"""Core PDF operations: combine, split, move pages, extract text."""

from pathlib import Path
from pypdf import PdfReader, PdfWriter


def combine_pdfs(paths: list[str], output: str) -> str:
    """Merge multiple PDFs into a single file.

    Args:
        paths: List of PDF file paths to combine (in order)
        output: Output file path for the merged PDF

    Returns:
        Path to the created merged PDF
    """
    writer = PdfWriter()

    for pdf_path in paths:
        reader = PdfReader(pdf_path)
        writer.append(reader)

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        writer.write(f)

    return str(output_path.resolve())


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

    Raises:
        ValueError: If page range is invalid (start < 1, end < start, etc.)
    """
    reader = PdfReader(path)
    total_pages = len(reader.pages)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    created_files = []

    for range_spec in page_ranges:
        start = range_spec["start"]
        end = range_spec["end"]
        filename = range_spec["filename"]

        # Validate range
        if start < 1:
            raise ValueError(f"Invalid start page {start}: must be >= 1")
        if end < start:
            raise ValueError(f"Invalid range: end ({end}) < start ({start})")
        if start > total_pages:
            raise ValueError(
                f"Start page {start} exceeds document length ({total_pages} pages)"
            )

        # Clamp end to document length (allow specifying end beyond doc length)
        end = min(end, total_pages)

        # Convert to 0-indexed
        start_idx = start - 1
        end_idx = end  # exclusive for range()

        writer = PdfWriter()
        for page_num in range(start_idx, end_idx):
            writer.add_page(reader.pages[page_num])

        file_path = output_path / filename
        with open(file_path, "wb") as f:
            writer.write(f)

        created_files.append(str(file_path.resolve()))

    return created_files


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
    reader = PdfReader(path)
    writer = PdfWriter()

    for page_num in page_order:
        idx = page_num - 1  # Convert to 0-indexed
        if 0 <= idx < len(reader.pages):
            writer.add_page(reader.pages[idx])

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        writer.write(f)

    return str(output_path.resolve())


def extract_text(path: str, pages: list[int] | None = None) -> dict:
    """Extract text from PDF pages.

    Args:
        path: Path to the PDF file
        pages: Optional list of 1-indexed page numbers to extract.
               If None, extracts from all pages.

    Returns:
        Dict with 'pages' key containing list of {page_number, text} dicts
    """
    reader = PdfReader(path)
    total_pages = len(reader.pages)

    if pages is None:
        page_indices = range(total_pages)
    else:
        page_indices = [p - 1 for p in pages if 0 < p <= total_pages]

    results = []
    for idx in page_indices:
        text = reader.pages[idx].extract_text() or ""
        results.append({
            "page_number": idx + 1,
            "text": text
        })

    return {
        "total_pages": total_pages,
        "pages": results
    }


def get_pdf_info(path: str) -> dict:
    """Get basic information about a PDF.

    Args:
        path: Path to the PDF file

    Returns:
        Dict with PDF metadata and page count
    """
    reader = PdfReader(path)
    metadata = reader.metadata or {}

    return {
        "path": str(Path(path).resolve()),
        "page_count": len(reader.pages),
        "metadata": {
            "title": metadata.get("/Title"),
            "author": metadata.get("/Author"),
            "subject": metadata.get("/Subject"),
            "creator": metadata.get("/Creator"),
            "producer": metadata.get("/Producer"),
        }
    }
