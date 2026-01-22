"""Document conversion utilities."""

import email
import platform
import shutil
import subprocess
from email import policy
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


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

    if source.suffix.lower() != '.docx':
        raise ValueError(f"Expected .docx file, got: {source.suffix}")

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

    Raises:
        FileNotFoundError: If source file not found
        ValueError: If image format not supported
        RuntimeError: If conversion fails
    """
    source = Path(image_path)
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {image_path}")

    supported_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.gif'}
    if source.suffix.lower() not in supported_extensions:
        raise ValueError(
            f"Unsupported image format: {source.suffix}. "
            f"Supported formats: {', '.join(supported_extensions)}"
        )

    if output:
        output_path = Path(output)
    else:
        output_path = source.with_suffix('.pdf')

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Set page dimensions
    if page_size.lower() == 'a4':
        page_width, page_height = 8.27 * inch, 11.69 * inch
    else:  # letter
        page_width, page_height = letter

    try:
        img = Image.open(source)

        # Handle multi-page images (TIFF)
        pages = []
        try:
            while True:
                pages.append(img.copy())
                img.seek(img.tell() + 1)
        except EOFError:
            pass

        if not pages:
            pages = [img]

        # Create PDF
        c = canvas.Canvas(str(output_path), pagesize=(page_width, page_height))

        for page_img in pages:
            # Convert to RGB if necessary (for PNG with transparency, etc.)
            if page_img.mode in ('RGBA', 'LA', 'P'):
                # Create white background
                background = Image.new('RGB', page_img.size, (255, 255, 255))
                if page_img.mode == 'P':
                    page_img = page_img.convert('RGBA')
                background.paste(page_img, mask=page_img.split()[-1] if page_img.mode == 'RGBA' else None)
                page_img = background
            elif page_img.mode != 'RGB':
                page_img = page_img.convert('RGB')

            # Calculate scaling to fit page with margins
            margin = 0.5 * inch
            max_width = page_width - 2 * margin
            max_height = page_height - 2 * margin

            img_width, img_height = page_img.size
            # Convert pixels to points (assuming 72 DPI for display, but preserve aspect ratio)
            scale_w = max_width / img_width
            scale_h = max_height / img_height
            scale = min(scale_w, scale_h, 1.0)  # Don't upscale

            draw_width = img_width * scale
            draw_height = img_height * scale

            # Center on page
            x = (page_width - draw_width) / 2
            y = (page_height - draw_height) / 2

            # Draw image
            c.drawInlineImage(page_img, x, y, width=draw_width, height=draw_height)
            c.showPage()

        c.save()

    except Exception as e:
        raise RuntimeError(f"Image conversion failed: {str(e)}")

    if not output_path.exists():
        raise RuntimeError("Conversion completed but output file not found")

    return str(output_path.resolve())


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

    Raises:
        FileNotFoundError: If source file not found
        ValueError: If email format not supported
        RuntimeError: If conversion fails
    """
    source = Path(email_path)
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {email_path}")

    ext = source.suffix.lower()
    if ext not in {'.eml', '.msg'}:
        raise ValueError(f"Unsupported email format: {ext}. Supported: .eml, .msg")

    if output:
        output_path = Path(output)
    else:
        output_path = source.with_suffix('.pdf')

    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if ext == '.eml':
            email_data = _parse_eml_file(source)
        else:  # .msg
            email_data = _parse_msg_file(source)

        _create_email_pdf(email_data, output_path, include_headers)

    except Exception as e:
        raise RuntimeError(f"Email conversion failed: {str(e)}")

    if not output_path.exists():
        raise RuntimeError("Conversion completed but output file not found")

    return str(output_path.resolve())


def _parse_eml_file(path: Path) -> dict:
    """Parse a .eml file and extract content."""
    with open(path, 'rb') as f:
        msg = email.message_from_binary_file(f, policy=policy.default)

    data = {
        'from': msg.get('From', ''),
        'to': msg.get('To', ''),
        'cc': msg.get('Cc', ''),
        'date': msg.get('Date', ''),
        'subject': msg.get('Subject', ''),
        'body': '',
        'attachments': []
    }

    # Extract body
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get('Content-Disposition', ''))

            if 'attachment' in content_disposition:
                filename = part.get_filename()
                if filename:
                    data['attachments'].append(filename)
            elif content_type == 'text/plain':
                try:
                    data['body'] = part.get_content()
                except Exception:
                    data['body'] = str(part.get_payload(decode=True), errors='replace')
            elif content_type == 'text/html' and not data['body']:
                # Use HTML only if no plain text available
                try:
                    html_content = part.get_content()
                    # Simple HTML to text conversion
                    import re
                    text = re.sub(r'<[^>]+>', '', html_content)
                    text = re.sub(r'\s+', ' ', text).strip()
                    data['body'] = text
                except Exception:
                    pass
    else:
        try:
            data['body'] = msg.get_content()
        except Exception:
            data['body'] = str(msg.get_payload(decode=True), errors='replace')

    return data


def _parse_msg_file(path: Path) -> dict:
    """Parse a .msg file and extract content."""
    try:
        import extract_msg
    except ImportError:
        raise RuntimeError(
            "extract-msg is not installed. Install with: pip install extract-msg\n"
            "This is required for .msg file conversion."
        )

    msg = extract_msg.Message(str(path))

    data = {
        'from': msg.sender or '',
        'to': msg.to or '',
        'cc': msg.cc or '',
        'date': str(msg.date) if msg.date else '',
        'subject': msg.subject or '',
        'body': msg.body or '',
        'attachments': [att.longFilename or att.shortFilename for att in msg.attachments if att.longFilename or att.shortFilename]
    }

    msg.close()
    return data


def _create_email_pdf(email_data: dict, output_path: Path, include_headers: bool) -> None:
    """Create a PDF from parsed email data."""
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.enums import TA_LEFT

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    styles = getSampleStyleSheet()
    header_style = ParagraphStyle(
        'EmailHeader',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=2,
        fontName='Helvetica-Bold'
    )
    value_style = ParagraphStyle(
        'EmailValue',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        leftIndent=50
    )
    body_style = ParagraphStyle(
        'EmailBody',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        alignment=TA_LEFT
    )

    story = []

    if include_headers:
        headers = [
            ('From:', email_data['from']),
            ('To:', email_data['to']),
            ('CC:', email_data['cc']),
            ('Date:', email_data['date']),
            ('Subject:', email_data['subject']),
        ]

        for label, value in headers:
            if value:  # Only include non-empty headers
                # Escape special characters for reportlab
                value = value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(f"<b>{label}</b> {value}", body_style))

        story.append(Spacer(1, 0.25*inch))

        # Separator line
        story.append(Paragraph("─" * 70, body_style))
        story.append(Spacer(1, 0.25*inch))

    # Body
    body_text = email_data['body']
    if body_text:
        # Escape and preserve formatting
        body_text = body_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        # Convert newlines to breaks
        body_text = body_text.replace('\n', '<br/>')
        story.append(Paragraph(body_text, body_style))

    # Attachments list
    if email_data['attachments']:
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("─" * 70, body_style))
        story.append(Spacer(1, 0.1*inch))
        story.append(Paragraph("<b>Attachments:</b>", body_style))
        for att in email_data['attachments']:
            att_escaped = att.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            story.append(Paragraph(f"• {att_escaped}", body_style))

    doc.build(story)


def get_conversion_info() -> dict:
    """Get information about available conversion methods.

    Returns:
        Dict with platform info and available conversion methods
    """
    system = platform.system().lower()

    info = {
        "platform": system,
        "word_to_pdf": {
            "available": False,
            "method": None,
            "notes": []
        },
        "image_to_pdf": {
            "available": False,
            "notes": []
        },
        "email_to_pdf": {
            "eml_available": False,
            "msg_available": False,
            "notes": []
        }
    }

    # Check Word-to-PDF capabilities
    docx2pdf_available = False
    libreoffice_available = False

    try:
        import docx2pdf
        docx2pdf_available = True
    except ImportError:
        info["word_to_pdf"]["notes"].append("docx2pdf not installed (pip install docx2pdf)")

    for path in ['libreoffice', 'soffice']:
        if shutil.which(path):
            libreoffice_available = True
            break

    if not libreoffice_available:
        info["word_to_pdf"]["notes"].append("LibreOffice not found in PATH")

    if system in ('windows', 'darwin'):
        info["word_to_pdf"]["method"] = "docx2pdf"
        info["word_to_pdf"]["available"] = docx2pdf_available
        if not docx2pdf_available:
            info["word_to_pdf"]["notes"].append(
                "For best results on Windows/Mac, install docx2pdf and MS Word"
            )
    else:
        info["word_to_pdf"]["method"] = "libreoffice"
        info["word_to_pdf"]["available"] = libreoffice_available
        if not libreoffice_available:
            info["word_to_pdf"]["notes"].append(
                "For Linux conversion, install LibreOffice"
            )

    # Check Image-to-PDF capabilities (Pillow + reportlab)
    try:
        from PIL import Image
        from reportlab.pdfgen import canvas
        info["image_to_pdf"]["available"] = True
    except ImportError as e:
        info["image_to_pdf"]["notes"].append(f"Missing dependency: {str(e)}")

    # Check Email-to-PDF capabilities
    # .eml support is built-in via Python's email module
    info["email_to_pdf"]["eml_available"] = True

    # .msg support requires extract-msg
    try:
        import extract_msg
        info["email_to_pdf"]["msg_available"] = True
    except ImportError:
        info["email_to_pdf"]["notes"].append(
            "extract-msg not installed (pip install extract-msg) - required for .msg files"
        )

    return info
