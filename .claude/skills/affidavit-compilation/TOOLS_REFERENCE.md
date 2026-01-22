# Legal PDF Tools Reference

Complete reference for MCP tools used in affidavit compilation.

## Conversion Tools

### get_conversion_info
Check which Word-to-PDF conversion methods are available on the current system.

```
get_conversion_info()
```

**Returns**: Available conversion methods (MS Word on Windows/Mac, LibreOffice on Linux)

**Use before**: Attempting any Word conversion to verify capability exists.

---

### convert_word_to_pdf
Convert a Word document (.docx) to PDF.

```
convert_word_to_pdf(docx_path, output)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `docx_path` | string | Path to the .docx file |
| `output` | string | Path for the output PDF |

**Requirements**: MS Word (Windows/Mac) or LibreOffice (Linux)

**Common issues**:
- File is password-protected
- File is corrupted
- Required software not installed

---

### convert_image_to_pdf
Convert an image file to PDF.

```
convert_image_to_pdf(image_path, output, page_size)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `image_path` | string | Path to the image file |
| `output` | string | Optional output path (defaults to same name with .pdf) |
| `page_size` | string | Page size: 'letter' (default) or 'a4' |

**Supported formats**: JPEG, PNG, TIFF, BMP, GIF

**Features**:
- Multi-page TIFFs produce multi-page PDFs
- Images are centered on page with 0.5" margins
- Transparency converted to white background
- Images scaled to fit (never upscaled)

**Example**:
```
convert_image_to_pdf(image_path="photo.jpg", output="exhibit_c.pdf")
```

---

### convert_email_to_pdf
Convert an email file (.eml or .msg) to PDF.

```
convert_email_to_pdf(email_path, output, include_headers)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `email_path` | string | Path to the email file (.eml or .msg) |
| `output` | string | Optional output path (defaults to same name with .pdf) |
| `include_headers` | boolean | Include From/To/CC/Date/Subject headers (default: True) |

**Supported formats**:
- `.eml` - Standard email format (built-in support)
- `.msg` - Outlook format (requires `extract-msg` package)

**Output includes**:
- Email headers (From, To, CC, Date, Subject)
- Full message body
- List of attachments (not embedded - handle separately as exhibits)

**Note**: Email attachments are listed but not embedded. They should be converted and added as separate exhibits.

**Example**:
```
convert_email_to_pdf(email_path="message.msg", output="exhibit_d.pdf")
```

---

## PDF Information

### get_pdf_info
Get metadata and page count for a PDF.

```
get_pdf_info(path)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF file |

**Returns**: Page count, metadata (title, author, creation date, etc.)

**Always run first** when working with unfamiliar PDFs.

---

## PDF Assembly

### combine_pdfs
Merge multiple PDFs into a single document.

```
combine_pdfs(paths, output)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `paths` | array | Ordered list of PDF paths to combine |
| `output` | string | Path for the merged output PDF |

**Order matters**: PDFs are combined in the order listed in the `paths` array.

**Example**:
```
combine_pdfs(
    paths=["affidavit.pdf", "exhibit_a.pdf", "exhibit_b.pdf"],
    output="compiled.pdf"
)
```

---

## Watermarks & Stamps

### add_watermark
Apply a watermark (under content) or stamp (over content) to a PDF.

```
add_watermark(path, watermark_pdf, output, over)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF to modify |
| `watermark_pdf` | string | Path to single-page PDF to apply |
| `output` | string | Path for the output PDF |
| `over` | boolean | `True` for stamp (over content), `False` for watermark (under) |

**For exhibit labels**: Use `over=True` to place labels on top of content.

---

### create_text_watermark
Generate a watermark PDF from text for use with `add_watermark`.

```
create_text_watermark(text, output, opacity, angle)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `text` | string | Text to display |
| `output` | string | Path for the watermark PDF |
| `opacity` | float | Transparency (0.0-1.0); use 0.2-0.4 for subtle watermarks |
| `angle` | number | Rotation in degrees; 45 is common for diagonal watermarks |

---

## Page Numbers

### add_page_numbers
Add page numbers to a PDF.

```
add_page_numbers(path, output, position, skip_pages)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |
| `output` | string | Path for the numbered PDF |
| `position` | string | Where to place numbers (see positions below) |
| `skip_pages` | array | Page numbers to skip (1-indexed) |

**Positions**:
- `bottom-left`, `bottom-center`, `bottom-right`
- `top-left`, `top-center`, `top-right`

**Example** (skip cover page):
```
add_page_numbers(
    path="document.pdf",
    output="numbered.pdf",
    position="bottom-center",
    skip_pages=[1]
)
```

---

## Whitespace Detection

### check_page_number_whitespace
Check standard page number positions for clear space.

```
check_page_number_whitespace(path, pages)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |
| `pages` | array | Page numbers to check (1-indexed); omit for all pages |

**Returns**: Availability of each standard position (bottom-left, bottom-center, etc.)

**Use before**: Adding page numbers, to find the best position.

---

### find_whitespace
Find clear areas matching specific size requirements.

```
find_whitespace(path, min_width_inches, min_height_inches, prefer)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |
| `min_width_inches` | float | Minimum width needed |
| `min_height_inches` | float | Minimum height needed |
| `prefer` | string | Preferred location (see options below) |

**Prefer options**: `bottom-right`, `bottom-left`, `top-right`, `top-left`, `bottom`, `top`, `any`

**Standard exhibit stamp**: 2.7" × 1.0" (but shrink for dense pages)

---

### find_largest_whitespace
Discover the largest available white space areas.

```
find_largest_whitespace(path, min_width_inches, min_height_inches, top_n)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |
| `min_width_inches` | float | Minimum width to consider |
| `min_height_inches` | float | Minimum height to consider |
| `top_n` | integer | Number of largest areas to return |

**Use when**: You need to know what space is actually available before designing a stamp.

---

## Validation

### check_bookmarks
Validate that all bookmarks point to valid pages.

```
check_bookmarks(path)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |

**Returns**: Bookmark tree with validation status for each bookmark.

**Run after**: Any page manipulation (split, combine, reorder) that could break bookmarks.

---

### check_links
Extract and validate internal/external links.

```
check_links(path)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |

**Returns**: List of links with validation status. Internal links checked for valid targets; external URLs extracted for review.

---

### check_margin_whitespace
Detect content near page edges that may be cut off during printing.

```
check_margin_whitespace(path, margin_inches)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |
| `margin_inches` | float | Margin size to check (1.0" is standard for filings) |

**Returns**: Pages with content in the margin zone.

**Court requirements**: Many courts require 1" margins; some require more.

---

### identify_document_breaks
Detect where separate documents begin within a combined PDF.

```
identify_document_breaks(path)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to the PDF |

**Returns**: Page numbers where new documents likely begin (based on "Page 1" markers, exhibit headers, etc.)

**Use when**: Splitting a combined filing back into individual documents.
