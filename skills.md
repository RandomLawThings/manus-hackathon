# Legal PDF Tools - Agent Skills Guide

This guide describes the MCP tools available for legal document work.

## General Workflow

1. **Start with `get_pdf_info`** - Always check page count and metadata before operating on a PDF
2. **Validate before finalizing** - Run validation tools (`check_bookmarks`, `check_links`, `check_margin_whitespace`) before delivering documents
3. **Check whitespace before adding overlays** - Use `check_page_number_whitespace` or `find_whitespace` before adding page numbers or stamps to ensure content won't overlap
4. **Work non-destructively** - All tools create new files; originals are never modified

## PDF Operations

Use these for assembling and reorganizing documents. Always verify page counts before and after operations.

### Combine PDFs
Merge multiple PDFs in order. Verify the input file order matches the desired output sequence.
```
combine_pdfs(paths=["doc1.pdf", "doc2.pdf"], output="merged.pdf")
```

### Split PDF
Extract page ranges into separate files. Pages are 1-indexed, inclusive. Use `identify_document_breaks` first if splitting a combined filing.
```
split_pdf(path="combined.pdf", page_ranges=[{"start": 1, "end": 5, "filename": "part1.pdf"}], output_dir="./output")
```

### Reorder Pages
Rearrange pages by specifying new order. The list must include all pages you want in the output.
```
move_pages(path="doc.pdf", page_order=[3, 1, 2], output="reordered.pdf")
```

### Extract Text
Pull text content for review or citation checking. Omit `pages` to extract all.
```
extract_text(path="doc.pdf", pages=[1, 2, 3])  # pages optional
```

### Get PDF Info
Check page count and metadata. Run this first when working with unfamiliar documents.
```
get_pdf_info(path="doc.pdf")
```

## Watermarks & Page Numbers

Use these to add overlays. Always check for clear space first to avoid covering content.

### Add Watermark/Stamp
Apply a single-page PDF as watermark (under content) or stamp (over content). Use `over=True` for stamps like "FILED" or exhibit labels.
```
add_watermark(path="doc.pdf", watermark_pdf="stamp.pdf", output="stamped.pdf", over=True)
```

### Create Text Watermark
Generate a watermark PDF for use with `add_watermark`. Use low opacity (0.2-0.4) for background watermarks.
```
create_text_watermark(text="DRAFT", output="watermark.pdf", opacity=0.3, angle=45)
```

### Add Page Numbers
Add page numbering. Use `skip_pages` for cover pages or exhibits. Always run `check_page_number_whitespace` first to verify the position is clear.
```
add_page_numbers(path="doc.pdf", output="numbered.pdf", position="bottom-center", skip_pages=[1])
```
Positions: `bottom-left`, `bottom-center`, `bottom-right`, `top-left`, `top-center`, `top-right`

## Validation

Run these before finalizing documents. Report any issues found to the user.

### Check Bookmarks
Verify all bookmarks point to valid pages. Run after any page manipulation (split, combine, reorder).
```
check_bookmarks(path="doc.pdf")
```

### Check Links
Validate internal links and extract external URLs. Broken links should be flagged for review.
```
check_links(path="doc.pdf")
```

### Check Margins
Detect content near page edges that may be cut off during printing. Use 1.0" for standard filings; courts may require specific margins.
```
check_margin_whitespace(path="doc.pdf", margin_inches=1.0)
```

### Check Page Number Positions
Verify standard page number positions are clear before adding numbering. Check results to pick the best position.
```
check_page_number_whitespace(path="doc.pdf", pages=[1, 2])
```

### Find Whitespace for Stamps
Locate clear areas for stamps or signatures. Use `find_whitespace` for specific size requirements or `find_largest_whitespace` to discover available space.
```
find_whitespace(path="doc.pdf", min_width_inches=2.7, min_height_inches=1.0, prefer="top-right")
find_largest_whitespace(path="doc.pdf", min_width_inches=1.0, min_height_inches=0.5, top_n=3)
```
Prefer options: `bottom-right`, `bottom-left`, `top-right`, `top-left`, `bottom`, `top`, `any`

### Stamping Best Practices

- **Check whitespace first** — Use `find_largest_whitespace` to discover what space is actually available before designing a stamp. Dense documents may require smaller stamps.
- **Account for print margins** — Keep stamps at least 0.5" from page edges. Use the margin parameters to exclude unprintable areas from whitespace search.
- **Size stamp to fit** — A 2.7" × 1.0" exhibit stamp is standard, but shrink to 2.0" × 0.9" or smaller for dense pages. The stamp must fit the whitespace, not the other way around.
- **Use transparent backgrounds** — Omit the white fill so underlying text remains visible if slight overlap occurs. Only use white backgrounds when completely covering content is acceptable.
- **Position stamps consistently** — Top-right is conventional for exhibit stamps. Cover pages have ample space; content pages may require bottom or side placement.
- **Verify after stamping** — Convert the stamped PDF to an image and visually confirm placement. Automated positioning can miss edge cases.
- **Create positioned overlay PDFs** — Generate full-page PDFs with stamps at exact coordinates, then merge with `add_watermark(over=True)` for precise placement.

### Identify Document Breaks
Detect where separate documents begin within a combined PDF. Use before splitting to find logical boundaries (looks for "Page 1" markers, exhibit headers, etc.).
```
identify_document_breaks(path="combined.pdf")
```

### Extract Citations
Find legal citations (Bluebook format) for review. Currently extracts but does not validate against legal databases.
```
check_citations(path="legal_doc.pdf")
```

## Conversion

### Word to PDF
Convert .docx files. On Windows/Mac requires MS Word installed; on Linux uses LibreOffice. Check availability with `get_conversion_info` first.
```
convert_word_to_pdf(docx_path="document.docx", output="document.pdf")
```

### Check Conversion Availability
Verify which conversion methods are available on the current system before attempting conversion.
```
get_conversion_info()
```
