# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an early-stage hackathon project to build open-source legal assistant tools. Currently in the design/planning phase with no implementation code yet.

## Project Goals

Provide open-source versions of tools needed for legal assistant work:

- **Document services:**

  - Convert Word to PDF 
  - Combine PDFs
  - Move pages
  - Page number / Stamp / watermark
    - Whitespace check: PDF-->image --> apply grid --> check for whitespace
    - Create overlay, merge
  - Identify document breaks (PDF) returns; pages where it things a document breaks
  - Split combined documents split (PDF, a set of filename and page numbers associated with that part)
  - PDF Sanity check
    - Check links
    - Citation checking (auto / manual)
    - Confirm bookmarks work (describe bookmark behavior)
    - Review against filing rules

- **Out of scope:** Word editing

- **Major components:** Matter data, Word/PDF tools, Todo list

## Current State

The project is implemented as an MCP server exposing legal PDF tools via FastMCP.

## Tech Stack

- **FastMCP** (>=2, <3) - MCP server framework
- **pypdf** (>=5) - Core PDF operations
- **pdf2image** - PDF to image conversion for whitespace checking
- **Pillow** - Image processing
- **reportlab** - PDF generation for overlays/watermarks
- **docx2pdf** (optional, Win/Mac) - Word to PDF conversion

## Project Structure

```
src/legal_pdf_tools/
├── __init__.py      # Package init
├── server.py        # FastMCP server with @mcp.tool definitions
├── pdf_ops.py       # combine, split, move pages, extract text
├── watermark.py     # stamps, watermarks, page numbers
├── validation.py    # bookmarks, links, whitespace, citations
└── conversion.py    # Word to PDF conversion
```

## Installation

```bash
# Install with uv
uv pip install -e .

# Or with pip
pip install -e .

# For Windows/Mac Word conversion
pip install -e ".[win-mac]"
```

## Running the Server

```bash
# Using fastmcp CLI
fastmcp run src/legal_pdf_tools/server.py

# Or as a module
python -m legal_pdf_tools.server

# Or using the installed script
legal-pdf-tools
```

## Available Tools

### PDF Operations
- `combine_pdfs(paths, output)` - Merge multiple PDFs
- `split_pdf(path, page_ranges, output_dir)` - Split PDF by page ranges
- `move_pages(path, page_order, output)` - Reorder pages
- `extract_text(path, pages)` - Extract text from pages
- `get_pdf_info(path)` - Get PDF metadata and page count

### Watermark & Stamping
- `add_watermark(path, watermark_pdf, output, over)` - Apply watermark/stamp
- `add_page_numbers(path, output, format_str, position, ...)` - Add page numbers
- `create_text_watermark(text, output, ...)` - Create watermark PDF

### Validation
- `check_bookmarks(path)` - Validate bookmark tree
- `check_links(path)` - Extract and validate links
- `check_whitespace(path, margin_inches)` - Check margins for content
- `identify_document_breaks(path)` - Detect document boundaries
- `check_citations(path)` - Extract legal citations (Bluebook format)

### Conversion
- `convert_word_to_pdf(docx_path, output)` - Convert Word to PDF
- `get_conversion_info()` - Check available conversion methods

## Development Commands

```bash
# Install in development mode
uv pip install -e .

# Run tests (when added)
pytest

# Type checking (when configured)
mypy src/legal_pdf_tools
```