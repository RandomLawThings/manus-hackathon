"""Document conversion utilities."""

import platform
import shutil
import subprocess
from pathlib import Path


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

    Raises:
        RuntimeError: If conversion fails or required tools are not available
    """
    source = Path(docx_path)
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {docx_path}")

    if not source.suffix.lower() in ('.docx', '.doc'):
        raise ValueError(f"Expected Word document, got: {source.suffix}")

    if output:
        output_path = Path(output)
    else:
        output_path = source.with_suffix('.pdf')

    output_path.parent.mkdir(parents=True, exist_ok=True)

    system = platform.system().lower()

    if system in ('windows', 'darwin'):
        # Use docx2pdf on Windows and Mac
        return _convert_with_docx2pdf(source, output_path)
    else:
        # Use LibreOffice on Linux
        return _convert_with_libreoffice(source, output_path)


def _convert_with_docx2pdf(source: Path, output_path: Path) -> str:
    """Convert using docx2pdf (Windows/Mac)."""
    try:
        from docx2pdf import convert
    except ImportError:
        raise RuntimeError(
            "docx2pdf is not installed. Install with: pip install docx2pdf\n"
            "Note: Requires Microsoft Word to be installed on the system."
        )

    try:
        convert(str(source), str(output_path))
    except Exception as e:
        raise RuntimeError(f"Conversion failed: {str(e)}")

    if not output_path.exists():
        raise RuntimeError("Conversion completed but output file not found")

    return str(output_path.resolve())


def _convert_with_libreoffice(source: Path, output_path: Path) -> str:
    """Convert using LibreOffice (Linux)."""
    # Find LibreOffice binary
    libreoffice_paths = [
        'libreoffice',
        'soffice',
        '/usr/bin/libreoffice',
        '/usr/bin/soffice',
        '/usr/local/bin/libreoffice',
    ]

    libreoffice_bin = None
    for path in libreoffice_paths:
        if shutil.which(path):
            libreoffice_bin = path
            break

    if not libreoffice_bin:
        raise RuntimeError(
            "LibreOffice not found. Install with:\n"
            "  Ubuntu/Debian: sudo apt install libreoffice\n"
            "  Fedora: sudo dnf install libreoffice\n"
            "  Arch: sudo pacman -S libreoffice-fresh"
        )

    # LibreOffice outputs to a directory, not a specific file
    output_dir = output_path.parent

    cmd = [
        libreoffice_bin,
        '--headless',
        '--convert-to', 'pdf',
        '--outdir', str(output_dir),
        str(source)
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Conversion timed out after 2 minutes")
    except Exception as e:
        raise RuntimeError(f"Failed to run LibreOffice: {str(e)}")

    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice conversion failed: {result.stderr}")

    # LibreOffice creates the file with the same base name
    expected_output = output_dir / (source.stem + '.pdf')

    if not expected_output.exists():
        raise RuntimeError(
            f"Conversion completed but output file not found at {expected_output}"
        )

    # Rename if different output path requested
    if expected_output != output_path:
        expected_output.rename(output_path)

    return str(output_path.resolve())


def get_conversion_info() -> dict:
    """Get information about available conversion methods.

    Returns:
        Dict with platform info and available conversion methods
    """
    system = platform.system().lower()

    info = {
        "platform": system,
        "recommended_method": None,
        "docx2pdf_available": False,
        "libreoffice_available": False,
        "notes": []
    }

    # Check docx2pdf
    try:
        import docx2pdf
        info["docx2pdf_available"] = True
    except ImportError:
        info["notes"].append("docx2pdf not installed (pip install docx2pdf)")

    # Check LibreOffice
    for path in ['libreoffice', 'soffice']:
        if shutil.which(path):
            info["libreoffice_available"] = True
            break

    if not info["libreoffice_available"]:
        info["notes"].append("LibreOffice not found in PATH")

    # Set recommended method
    if system in ('windows', 'darwin'):
        info["recommended_method"] = "docx2pdf"
        if not info["docx2pdf_available"]:
            info["notes"].append(
                "For best results on Windows/Mac, install docx2pdf and MS Word"
            )
    else:
        info["recommended_method"] = "libreoffice"
        if not info["libreoffice_available"]:
            info["notes"].append(
                "For Linux conversion, install LibreOffice"
            )

    return info
