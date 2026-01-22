---
name: affidavit-compilation
description: Combine Word affidavits with exhibits (PDF, Word, images, emails, or other formats) into a single organized document for filing. Use when compiling affidavits with exhibits, merging supporting documents, assembling exhibit packages, or organizing legal document bundles.
allowed-tools:
  - Read
  - Glob
  - Bash(python3:*)
  - mcp__legal-pdf-tools__convert_word_to_pdf
  - mcp__legal-pdf-tools__convert_image_to_pdf
  - mcp__legal-pdf-tools__convert_email_to_pdf
  - mcp__legal-pdf-tools__get_conversion_info
  - mcp__legal-pdf-tools__combine_pdfs
  - mcp__legal-pdf-tools__get_pdf_info
  - mcp__legal-pdf-tools__add_page_numbers
  - mcp__legal-pdf-tools__add_watermark
  - mcp__legal-pdf-tools__create_text_watermark
  - mcp__legal-pdf-tools__find_whitespace
  - mcp__legal-pdf-tools__find_largest_whitespace
  - mcp__legal-pdf-tools__check_page_number_whitespace
  - mcp__legal-pdf-tools__check_bookmarks
  - mcp__legal-pdf-tools__check_links
  - mcp__legal-pdf-tools__check_margin_whitespace
  - mcp__legal-pdf-tools__identify_document_breaks
---

# Affidavit Compilation Workflow

Combine a Word affidavit with exhibits into a single, properly formatted legal document ready for filing.

## Overview

This skill guides the assembly of:
- **Affidavit**: Word document (.docx) containing the sworn statement
- **Exhibits**: Documents in various formats referenced in the affidavit (Exhibit A, B, C, etc.)

**Supported exhibit formats**:
- PDF files (.pdf) - used directly
- Word documents (.docx) - converted to PDF
- Images (.jpg, .png, .tiff, .bmp) - converted to PDF
- Emails (.msg, .eml) - printed/exported to PDF
- Other formats - may require manual conversion

Into a single compiled PDF with optional page numbering and exhibit stamps.

## Step 1: Gather Information

Ask the user for:
1. **Jurisdiction** - Which court will this be filed in?
   - Check `jurisdictions/` folder for available rule sets
   - If not found, ask user for court rules or use general Canadian conventions
2. **Affidavit location** - Path to the .docx file
3. **Exhibit files** - Paths to all exhibits (note the format of each: PDF, Word, image, email, etc.)
4. **Exhibit order** - Confirm sequence (typically A, B, C as referenced in affidavit)
5. **Output preferences**:
   - Add page numbers? (check jurisdiction requirements)
   - Add exhibit stamps/labels? (usually required)
   - Output filename and location

## Step 1b: Load Jurisdiction Rules

Based on the user's jurisdiction, load the appropriate rules file:

```
Read: jurisdictions/[jurisdiction].md
```

**Available jurisdictions:**
- `bc-supreme-court.md` - British Columbia Supreme Court
- `ontario-superior-court.md` - Ontario Superior Court of Justice

If jurisdiction not found, inform the user and:
- Ask if they can provide court rules
- Offer to proceed with general Canadian conventions
- Recommend verifying requirements with the court

**Key jurisdiction-specific elements to note:**
- Exhibit labeling format (usually "Exhibit A", "Exhibit B")
- Exhibit stamp/certificate text (varies by jurisdiction)
- Jurat format (sworn vs affirmed, location format)
- Page numbering requirements
- E-filing requirements (bookmarks, file naming, etc.)

## Step 2: Assess Source Files and Check Conversion Capability

### Check conversion capability
```
get_conversion_info()
```
Verify Word-to-PDF conversion is available on this system.

### Categorize exhibits by format
Group exhibits into:
- **Ready to use**: PDF files
- **Need conversion**: Word documents (.docx), images, emails
- **Manual conversion required**: Unsupported formats

### Examine PDF exhibits
For exhibits already in PDF format:
```
get_pdf_info(path="exhibit_a.pdf")
```
Record page counts for planning. Confirm files are readable and not corrupted.

### Report findings
Tell the user:
- Which exhibits are ready (PDFs)
- Which exhibits need conversion (and what format they are)
- Any files that require manual conversion before proceeding

## Step 3: Convert Affidavit and Exhibits to PDF

### Convert the Word affidavit
```
convert_word_to_pdf(docx_path="affidavit.docx", output="affidavit.pdf")
```

### Convert Word exhibits
For each .docx exhibit:
```
convert_word_to_pdf(docx_path="exhibit_b.docx", output="exhibit_b.pdf")
```

### Convert image exhibits
For image files (.jpg, .jpeg, .png, .tiff, .bmp, .gif):
```
convert_image_to_pdf(image_path="exhibit_c.jpg", output="exhibit_c.pdf", page_size="letter")
```

Features:
- Images centered on page with 0.5" margins
- Multi-page TIFFs produce multi-page PDFs
- Transparency converted to white background

### Convert email exhibits
For email files (.eml or .msg):
```
convert_email_to_pdf(email_path="exhibit_d.msg", output="exhibit_d.pdf", include_headers=True)
```

Note: Email attachments are listed but not embedded. Extract and convert attachments as separate exhibits if needed.

### Verify all conversions
For each converted file:
```
get_pdf_info(path="exhibit_x.pdf")
```
Confirm conversion succeeded and note page counts.

## Step 4: Stamp Exhibits (Jurisdiction-Specific)

Exhibit stamps are typically **required** and must follow jurisdiction-specific formats.

### Check jurisdiction exhibit certificate requirements

Refer to the loaded jurisdiction rules for:
- Exact certificate text (varies by court)
- Required signature lines
- Deponent name and date format

**BC Supreme Court format:**
```
This is Exhibit "A" referred to in the
Affidavit of [DEPONENT NAME]
sworn before me this ___ day
of _________, 20___

_________________________________
A Commissioner for Taking
Affidavits for British Columbia
```

**Ontario Superior Court format:**
```
EXHIBIT "A"

This is Exhibit "A" to the
affidavit of [DEPONENT NAME]
sworn [or affirmed] before me
this ___ day of ________, 20__

_________________________________
Commissioner for Taking Affidavits
(or as may be)
```

### Find whitespace for stamp placement
```
find_largest_whitespace(path="exhibit_a.pdf", min_width_inches=2.5, min_height_inches=1.25, top_n=3)
```

Recommended minimum dimensions:
- BC Supreme Court: 2.5" × 1.25"
- Ontario Superior Court: 2.5" × 1.5"

Position: Top-right corner of first page (preferred)

### Create exhibit stamp PDF

Generate a stamp PDF containing:
1. The jurisdiction-specific certificate text
2. Placeholder lines for date and commissioner signature
3. The exhibit letter (A, B, C, etc.)
4. Deponent's name as stated in the affidavit

### Apply stamp
```
add_watermark(path="exhibit_a.pdf", watermark_pdf="exhibit_a_stamp.pdf", output="exhibit_a_stamped.pdf", over=True)
```

Repeat for each exhibit (B, C, etc.), incrementing the letter.

### Important notes
- Stamps must not obscure document content
- Commissioner must sign each exhibit stamp at time of swearing/affirming
- If insufficient whitespace, consider adding an exhibit cover page

## Step 5: Combine Documents

Assemble in order - affidavit first, then exhibits:
```
combine_pdfs(
    paths=["affidavit.pdf", "exhibit_a_stamped.pdf", "exhibit_b_stamped.pdf", "exhibit_c_stamped.pdf"],
    output="compiled_affidavit.pdf"
)
```

## Step 6: Add Page Numbers (If Requested)

### Check available positions
```
check_page_number_whitespace(path="compiled_affidavit.pdf", pages=[1, 2, 3])
```

### Apply page numbers
```
add_page_numbers(
    path="compiled_affidavit.pdf",
    output="compiled_affidavit_numbered.pdf",
    position="bottom-center",
    skip_pages=[1]  # Optional: skip cover page
)
```

Common positions: `bottom-center`, `bottom-right`, `top-right`

## Step 7: Final Validation (Jurisdiction-Specific)

Run validation checks on the compiled document:

```
check_bookmarks(path="final.pdf")
check_links(path="final.pdf")
check_margin_whitespace(path="final.pdf", margin_inches=1.0)
```

### General checks
- Broken bookmarks or links
- Content too close to margins (may be cut off when printed)
- Page numbers present and sequential

### Jurisdiction-specific checklist

**BC Supreme Court:**
- [ ] Minimum 12-point font throughout
- [ ] 1-inch margins minimum
- [ ] Page numbers on all pages
- [ ] Exhibit stamps include commissioner signature line
- [ ] Single PDF under 25 MB (or split into volumes)

**Ontario Superior Court:**
- [ ] Minimum 12-point font (10pt for footnotes only)
- [ ] 1-inch margins minimum
- [ ] Continuous page numbering through exhibits
- [ ] Backsheet included (if paper filing)
- [ ] PDF bookmarks for affidavit and each exhibit (CaseLines)
- [ ] Document is searchable/OCR text

### Remind user of signing requirements
- Commissioner must sign jurat
- Commissioner must sign each exhibit certificate
- Date must match across all signatures

## Step 8: Deliver

Provide the user with:
- **Final file path**
- **Total page count**
- **Document structure** (affidavit pages, then exhibit page ranges)
- **Validation results** (pass/fail for each check)
- **Jurisdiction-specific reminders**:
  - Filing system requirements (e.g., CaseLines bookmarks for Ontario)
  - Maximum file size limits
  - What commissioner needs to sign

## Important Notes

- **Non-destructive**: All operations create new files; originals are never modified
- **Exhibit order**: Always confirm sequence with user before combining
- **Jurisdiction rules**: Apply rules from the loaded jurisdiction file
- **Page numbering**: Check jurisdiction requirements (Ontario requires continuous; others may vary)
- **E-filing prep**: Some jurisdictions require bookmarks, OCR, specific naming conventions
- **Commissioner signatures**: Remind user that exhibit stamps need commissioner signature at swearing

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Word conversion fails | Check `get_conversion_info()` for available methods; ensure file isn't password-protected |
| PDF unreadable | File may be corrupted or encrypted; ask user to provide clean copy |
| Image conversion issues | Check image isn't corrupted; verify format is supported; try alternative conversion method |
| Email conversion fails | Try exporting from email client directly; ensure .msg/.eml file is complete |
| Unsupported format | Ask user to manually convert to PDF or provide alternative format |
| No whitespace for stamps | Use smaller stamp size or different position; see `find_largest_whitespace` results |
| Margin warnings | Content may be cut off when printed; user should review affected pages |

For detailed tool documentation, see [TOOLS_REFERENCE.md](TOOLS_REFERENCE.md).
For example workflows, see [EXAMPLES.md](EXAMPLES.md).
For jurisdiction-specific rules, see [jurisdictions/README.md](jurisdictions/README.md).
