# Building an AI-Powered Legal Document Processing Pipeline

## From PDF Chaos to Exhibit-Stamped Order in One Session

Legal document preparation is tedious. Splitting combined filings, identifying document boundaries, finding clear space for exhibit stamps, and reassembling everything correctly—it's hours of manual work that's easy to get wrong.

In a single working session, we built a pipeline that automates the entire process.

### The Problem

We started with a collection of court filings—combined PDFs containing notices, orders, schedules, and exhibits all merged together. The task: split them intelligently, stamp each section as an exhibit (A through E), and recombine into a properly marked document.

### Stage 1: Finding Document Breaks

The first challenge was identifying where one document ends and another begins. We built a hybrid detection system:

1. **Text extraction** pulls content from each page using pypdf
2. **Sliding window LLM analysis** sends ~5 pages at a time to Claude Sonnet, asking it to estimate break likelihood at each page boundary
3. **Image verification** converts high-confidence candidates to images and has the LLM visually confirm whether it's a real document transition

This two-stage approach is cost-efficient—text analysis is cheap, and we only spend tokens on images for pages that actually need visual inspection.

### Stage 2: Understanding Document Hierarchy

For complex filings with nested schedules (a Receivership Order containing its own Schedules A, B, C), we manually reviewed pages using text extraction and image conversion. This revealed a clear hierarchy: a Notice of Application containing four top-level schedules, each potentially containing their own sub-schedules.

### Stage 3: Smart Stamp Placement

Exhibit stamps need clear whitespace. We built `find_largest_whitespace()`—a function that:

- Scans pages at configurable DPI
- Uses integral images for efficient rectangle queries
- Returns the N largest clear regions, ranked by area
- Respects separate margins for top/bottom/left/right (for printable area)

Dense pages like court filings have limited space. The tool found that our standard 2.7" × 1.0" stamp wouldn't fit on the Notice of Application's first page without overlap. But a 2.0" × 0.9" compact version fit perfectly in the top-right corner.

### Stage 4: Transparent Overlays

For pages where some overlap is unavoidable, we made stamps transparent—no white background fill. The border and text appear, but underlying content shows through. For cover pages with ample whitespace, this works cleanly.

### The Result

From a 54-page combined filing, we produced:
- 5 separate schedule documents
- Each with its first page stamped (Exhibit A through E)
- Stamps positioned in verified whitespace
- Everything recombined into a single court-ready document

The entire pipeline—from raw PDF to stamped output—runs through an MCP server exposing tools like `split_pdf`, `find_largest_whitespace`, `add_watermark`, and `combine_pdfs`. An AI agent can orchestrate the full workflow, or a human can call individual tools as needed.

### Key Lessons

- **Size stamps to fit the space, not the other way around.** Check available whitespace first.
- **Hybrid LLM approaches save cost.** Use cheap text analysis to find candidates, expensive vision only for verification.
- **Print margins matter.** 0.5" from edges is the minimum safe zone.
- **Transparency beats occlusion.** When overlap is unavoidable, let content show through.

The tools are open source. The workflow is reproducible. What used to take hours now takes minutes.
