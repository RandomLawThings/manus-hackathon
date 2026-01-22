# Affidavit Compilation Examples

Real-world scenarios for compiling affidavits with exhibits.

---

## Example 1: Mixed Format Exhibits (Word, Images, Emails)

### Scenario
User has exhibits in multiple formats:
- `jones_affidavit.docx` - 4-page sworn statement
- `exhibit_a_contract.pdf` - 8-page signed contract (already PDF)
- `exhibit_b_letter.docx` - 2-page Word document
- `exhibit_c_photo.jpg` - photograph from phone
- `exhibit_d_email.msg` - Outlook email with attachment
- `exhibit_e_receipt.png` - screenshot of payment

### Workflow

**Step 1: Check conversion availability**
```
get_conversion_info()
→ "MS Word available via COM automation"
→ "Image conversion available via Pillow"
```

**Step 2: Categorize exhibits by format**
```
Ready (PDF):     exhibit_a_contract.pdf
Need conversion: exhibit_b_letter.docx (Word)
                 exhibit_c_photo.jpg (Image)
                 exhibit_d_email.msg (Email)
                 exhibit_e_receipt.png (Image)
```

**Step 3: Get info on PDF exhibit**
```
get_pdf_info(path="exhibit_a_contract.pdf")
→ 8 pages
```

**Step 4: Convert all non-PDF exhibits**

Convert Word affidavit:
```
convert_word_to_pdf(docx_path="jones_affidavit.docx", output="jones_affidavit.pdf")
→ 4 pages
```

Convert Word exhibit:
```
convert_word_to_pdf(docx_path="exhibit_b_letter.docx", output="exhibit_b_letter.pdf")
→ 2 pages
```

Convert images to PDF:
```
# Convert JPG photo
convert_image_to_pdf(image_path="exhibit_c_photo.jpg", output="exhibit_c_photo.pdf")
→ 1 page

# Convert PNG screenshot
convert_image_to_pdf(image_path="exhibit_e_receipt.png", output="exhibit_e_receipt.pdf")
→ 1 page
```

Convert email:
```
# Export email with headers preserved
convert_email_to_pdf(email_path="exhibit_d_email.msg", output="exhibit_d_email.pdf")
→ 3 pages (email body + attachment)
```

**Step 5: Verify all conversions**
```
get_pdf_info(path="exhibit_b_letter.pdf") → 2 pages
get_pdf_info(path="exhibit_c_photo.pdf") → 1 page
get_pdf_info(path="exhibit_d_email.pdf") → 3 pages
get_pdf_info(path="exhibit_e_receipt.pdf") → 1 page
```

Total: 4 (affidavit) + 8 + 2 + 1 + 3 + 1 = 19 pages

**Step 6: Combine all documents**
```
combine_pdfs(
    paths=[
        "jones_affidavit.pdf",
        "exhibit_a_contract.pdf",
        "exhibit_b_letter.pdf",
        "exhibit_c_photo.pdf",
        "exhibit_d_email.pdf",
        "exhibit_e_receipt.pdf"
    ],
    output="jones_affidavit_compiled.pdf"
)
```

**Step 7: Add page numbers and validate**
```
add_page_numbers(
    path="jones_affidavit_compiled.pdf",
    output="jones_affidavit_final.pdf",
    position="bottom-center"
)

check_margin_whitespace(path="jones_affidavit_final.pdf", margin_inches=1.0)
→ All pages pass
```

**Result**: 19-page compiled affidavit with exhibits from 5 different source formats.

---

## Example 2: Basic Affidavit with PDF Exhibits

### Scenario
User has all exhibits already in PDF format:
- `smith_affidavit.docx` - 5-page sworn statement
- `exhibit_a_contract.pdf` - 12-page contract
- `exhibit_b_emails.pdf` - 8 pages of email correspondence
- `exhibit_c_photo.pdf` - 1-page photograph

### Workflow

**Step 1: Check conversion availability**
```
get_conversion_info()
→ "MS Word available via COM automation"
```

**Step 2: Get info on all files**
```
get_pdf_info(path="exhibit_a_contract.pdf")
→ 12 pages

get_pdf_info(path="exhibit_b_emails.pdf")
→ 8 pages

get_pdf_info(path="exhibit_c_photo.pdf")
→ 1 page
```

Total exhibit pages: 21. After conversion, expect ~26 total pages.

**Step 3: Convert affidavit**
```
convert_word_to_pdf(
    docx_path="smith_affidavit.docx",
    output="smith_affidavit.pdf"
)

get_pdf_info(path="smith_affidavit.pdf")
→ 5 pages
```

**Step 4: Combine all documents**
```
combine_pdfs(
    paths=[
        "smith_affidavit.pdf",
        "exhibit_a_contract.pdf",
        "exhibit_b_emails.pdf",
        "exhibit_c_photo.pdf"
    ],
    output="smith_affidavit_compiled.pdf"
)
```

**Step 5: Add page numbers**
```
check_page_number_whitespace(path="smith_affidavit_compiled.pdf", pages=[1, 6, 14])
→ bottom-center clear on all checked pages

add_page_numbers(
    path="smith_affidavit_compiled.pdf",
    output="smith_affidavit_final.pdf",
    position="bottom-center"
)
```

**Step 6: Validate**
```
check_bookmarks(path="smith_affidavit_final.pdf")
→ No bookmarks present

check_links(path="smith_affidavit_final.pdf")
→ 2 external URLs found (no broken internal links)

check_margin_whitespace(path="smith_affidavit_final.pdf", margin_inches=1.0)
→ All pages pass
```

**Result**: 26-page compiled affidavit ready for filing.

---

## Example 2: Affidavit with Exhibit Stamps

### Scenario
Court requires exhibit labels on first page of each exhibit. User wants "EXHIBIT A", "EXHIBIT B", etc. stamped in top-right corner.

### Workflow

**Step 1: Check whitespace on exhibit first pages**
```
find_largest_whitespace(
    path="exhibit_a.pdf",
    min_width_inches=2.0,
    min_height_inches=0.5,
    top_n=3
)
→ Top-right: 3.2" × 1.5" available
→ Bottom-right: 4.0" × 1.0" available
```

Good - top-right has space for standard exhibit stamp.

**Step 2: Create exhibit stamp PDFs**

For each exhibit, create a positioned overlay PDF with the label text at specific coordinates. The stamp should be:
- Text: "EXHIBIT A" (or B, C, etc.)
- Position: Top-right, ~0.75" from top and right edges
- Font: Bold, readable size (14-18pt)
- Background: Transparent or light box

**Step 3: Apply stamps to exhibits**
```
add_watermark(
    path="exhibit_a.pdf",
    watermark_pdf="stamp_exhibit_a.pdf",
    output="exhibit_a_stamped.pdf",
    over=True
)

add_watermark(
    path="exhibit_b.pdf",
    watermark_pdf="stamp_exhibit_b.pdf",
    output="exhibit_b_stamped.pdf",
    over=True
)
```

**Step 4: Convert and combine**
```
convert_word_to_pdf(docx_path="affidavit.docx", output="affidavit.pdf")

combine_pdfs(
    paths=[
        "affidavit.pdf",
        "exhibit_a_stamped.pdf",
        "exhibit_b_stamped.pdf"
    ],
    output="affidavit_with_exhibits.pdf"
)
```

**Step 5: Add page numbers, validate, deliver**

---

## Example 3: Dense Exhibits with Limited Whitespace

### Scenario
Exhibits are dense legal documents with minimal margins. Standard stamp won't fit.

### Workflow

**Step 1: Assess available space**
```
find_largest_whitespace(
    path="dense_exhibit.pdf",
    min_width_inches=1.0,
    min_height_inches=0.3,
    top_n=5
)
→ Top-right: 1.5" × 0.4" (largest available)
→ Bottom-center: 2.0" × 0.3"
```

**Step 2: Adapt stamp size**

Standard 2.7" × 1.0" won't fit. Options:
- Shrink to 1.4" × 0.35" for top-right
- Use bottom-center position with 1.9" × 0.25" stamp
- Use smaller font and tighter margins

**Step 3: Create compact stamp**

Design stamp at 1.4" × 0.35":
- Text: "EX. A" (abbreviated)
- Font: 10pt bold
- Minimal padding

**Step 4: Proceed with stamping and compilation**

---

## Example 4: Affidavit with Exhibit Separator Pages

### Scenario
Court requires blank separator pages with exhibit labels between the affidavit and each exhibit.

### Workflow

**Step 1: Create separator pages**

Generate single-page PDFs for each exhibit:
- `separator_a.pdf` - Centered text: "EXHIBIT A"
- `separator_b.pdf` - Centered text: "EXHIBIT B"

**Step 2: Combine with separators**
```
combine_pdfs(
    paths=[
        "affidavit.pdf",
        "separator_a.pdf",
        "exhibit_a.pdf",
        "separator_b.pdf",
        "exhibit_b.pdf"
    ],
    output="affidavit_with_separators.pdf"
)
```

**Step 3: Page numbering consideration**

Decide whether to:
- Number all pages continuously (including separators)
- Skip separator pages: `skip_pages=[6, 19]` (wherever separators land)

---

## Example 5: Re-compiling After Exhibit Update

### Scenario
User needs to replace Exhibit B with an updated version after initial compilation.

### Workflow

**Step 1: Identify exhibit boundaries**
```
identify_document_breaks(path="compiled_affidavit.pdf")
→ Breaks detected at pages: 1, 6, 18, 26
  Page 1: Affidavit starts
  Page 6: Exhibit A starts
  Page 18: Exhibit B starts
  Page 26: Exhibit C starts
```

**Step 2: Option A - Rebuild from sources**

If original files are available, simply re-run the combination with the new exhibit:
```
combine_pdfs(
    paths=[
        "affidavit.pdf",
        "exhibit_a.pdf",
        "exhibit_b_revised.pdf",  # Updated version
        "exhibit_c.pdf"
    ],
    output="compiled_affidavit_v2.pdf"
)
```

**Step 2: Option B - Split and recombine**

If only the compiled PDF is available:
```
split_pdf(
    path="compiled_affidavit.pdf",
    page_ranges=[
        {"start": 1, "end": 5, "filename": "affidavit.pdf"},
        {"start": 6, "end": 17, "filename": "exhibit_a.pdf"},
        {"start": 26, "end": 30, "filename": "exhibit_c.pdf"}
    ],
    output_dir="./split_parts"
)

combine_pdfs(
    paths=[
        "./split_parts/affidavit.pdf",
        "./split_parts/exhibit_a.pdf",
        "exhibit_b_revised.pdf",
        "./split_parts/exhibit_c.pdf"
    ],
    output="compiled_affidavit_v2.pdf"
)
```

---

## Common Patterns

### Handling mixed format exhibits
When exhibits come in various formats:
1. **Categorize first**: Group by PDF (ready), Word (convert), images (convert), emails (convert), other (manual)
2. **Convert before combining**: All exhibits must be PDF before `combine_pdfs`
3. **Verify each conversion**: Run `get_pdf_info` after every conversion to confirm success
4. **Track page counts**: Note pages for each converted exhibit to verify final total

### Checking files before processing
Always run `get_pdf_info` on every PDF input file before combining. This catches:
- Corrupted files
- Password-protected PDFs
- Unexpected page counts

### Validation checklist
Before delivering any compiled document:
```
check_bookmarks(path)     # Bookmarks valid?
check_links(path)         # Links working?
check_margin_whitespace(path, margin_inches=1.0)  # Content printable?
```

### Output naming convention
Use descriptive names that indicate the document state:
- `smith_affidavit.pdf` - Converted from Word
- `smith_affidavit_compiled.pdf` - Combined with exhibits
- `smith_affidavit_final.pdf` - With page numbers, ready for filing

### Page count tracking
Track expected vs. actual page counts at each step:
```
Affidavit: 5 pages
Exhibit A: 12 pages
Exhibit B: 8 pages
Exhibit C: 1 page
-----------------
Expected total: 26 pages
Actual (after combine): 26 pages ✓
```
