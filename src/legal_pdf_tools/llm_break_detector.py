"""LLM-based document break detection with sliding window and image verification.

This module uses a two-stage approach:
1. Text extraction with sliding window LLM analysis to identify candidate breaks
2. Image-based verification for high-confidence candidates

Uses Claude Sonnet for both stages.
"""

import base64
import io
import json
from pathlib import Path
from typing import Optional

from anthropic import Anthropic
from dotenv import load_dotenv
from pypdf import PdfReader

# Load environment variables from .env file
load_dotenv()

# Optional: pdf2image for image verification
try:
    from pdf2image import convert_from_path
    HAS_PDF2IMAGE = True
except ImportError:
    HAS_PDF2IMAGE = False


def extract_text_by_page(pdf_path: str) -> list[dict]:
    """Extract text from each page of a PDF.

    Returns:
        List of dicts with 'page' (1-indexed) and 'text' keys
    """
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({
            "page": i + 1,
            "text": text[:4000]  # Truncate very long pages to manage tokens
        })
    return pages


def analyze_window_for_breaks(
    client: Anthropic,
    pages: list[dict],
    window_start: int,
    window_size: int = 5,
    model: str = "claude-sonnet-4-5-20250929"
) -> list[dict]:
    """Analyze a window of pages for potential document breaks.

    Args:
        client: Anthropic client
        pages: List of page dicts with 'page' and 'text'
        window_start: Starting index (0-based) of the window
        window_size: Number of pages in the window
        model: Model to use

    Returns:
        List of dicts with 'page' and 'break_likelihood' (0-100)
    """
    window_end = min(window_start + window_size, len(pages))
    window_pages = pages[window_start:window_end]

    if len(window_pages) < 2:
        return []

    # Build the prompt with page texts
    page_texts = []
    for p in window_pages:
        page_texts.append(f"=== PAGE {p['page']} ===\n{p['text'][:2000]}\n")

    prompt = f"""Analyze these consecutive PDF pages and identify where document breaks (transitions between separate documents) likely occur.

A document break is where one document ends and a completely different document begins - NOT just a new section or chapter within the same document.

Signs of a document break:
- Page numbering resets to 1
- Completely different document type (e.g., from a motion to an exhibit)
- Different letterhead, parties, or case caption
- "EXHIBIT A" or similar exhibit markers
- Significant change in formatting/style suggesting a different source document

{chr(10).join(page_texts)}

For each page boundary in this window (between consecutive pages), estimate the likelihood (0-100) that a document break occurs AFTER that page.

Respond in JSON format:
{{
  "analysis": [
    {{"after_page": <page_number>, "likelihood": <0-100>, "reason": "<brief reason>"}},
    ...
  ]
}}

Only include boundaries where likelihood > 10. Be conservative - most page boundaries are NOT document breaks."""

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    # Parse response
    response_text = response.content[0].text

    # Extract JSON from response
    try:
        # Try to find JSON in the response
        start = response_text.find('{')
        end = response_text.rfind('}') + 1
        if start >= 0 and end > start:
            data = json.loads(response_text[start:end])
            return data.get("analysis", [])
    except json.JSONDecodeError:
        pass

    return []


def sliding_window_analysis(
    client: Anthropic,
    pages: list[dict],
    window_size: int = 5,
    step_size: int = 2,
    model: str = "claude-sonnet-4-5-20250929"
) -> dict[int, list[dict]]:
    """Run sliding window analysis across all pages.

    Args:
        client: Anthropic client
        pages: List of page dicts
        window_size: Size of each window
        step_size: How many pages to advance each step
        model: Model to use

    Returns:
        Dict mapping page numbers to list of break assessments from different windows
    """
    all_assessments: dict[int, list[dict]] = {}

    total_pages = len(pages)
    window_start = 0

    while window_start < total_pages - 1:
        print(f"  Analyzing window starting at page {window_start + 1}...")

        results = analyze_window_for_breaks(
            client, pages, window_start, window_size, model
        )

        for result in results:
            page_num = result["after_page"]
            if page_num not in all_assessments:
                all_assessments[page_num] = []
            all_assessments[page_num].append(result)

        window_start += step_size

    return all_assessments


def aggregate_assessments(assessments: dict[int, list[dict]], total_pages: int) -> list[dict]:
    """Aggregate multiple assessments for each page into a single score.

    Args:
        assessments: Dict mapping page numbers to list of assessments
        total_pages: Total number of pages in the PDF

    Returns:
        List of dicts with 'page', 'avg_likelihood', 'max_likelihood', 'assessments'
    """
    results = []

    for page_num, page_assessments in sorted(assessments.items()):
        # Skip the last page - can't have a break after the final page
        if page_num >= total_pages:
            continue

        likelihoods = [a["likelihood"] for a in page_assessments]
        reasons = [a.get("reason", "") for a in page_assessments]

        results.append({
            "page": page_num,
            "avg_likelihood": sum(likelihoods) / len(likelihoods),
            "max_likelihood": max(likelihoods),
            "num_assessments": len(page_assessments),
            "reasons": reasons
        })

    return results


def verify_break_with_images(
    client: Anthropic,
    pdf_path: str,
    break_page: int,
    model: str = "claude-sonnet-4-5-20250929",
    dpi: int = 150
) -> dict:
    """Verify a potential break by examining images of surrounding pages.

    Args:
        client: Anthropic client
        pdf_path: Path to PDF
        break_page: Page number where break is suspected (break would be AFTER this page)
        model: Model to use
        dpi: Resolution for image conversion

    Returns:
        Dict with 'confirmed', 'confidence', and 'reason'
    """
    if not HAS_PDF2IMAGE:
        return {
            "confirmed": None,
            "confidence": 0,
            "reason": "pdf2image not installed - cannot verify with images"
        }

    try:
        from pdf2image import convert_from_path
    except Exception as e:
        return {
            "confirmed": None,
            "confidence": 0,
            "reason": f"pdf2image import error: {e}"
        }

    reader = PdfReader(pdf_path)
    total_pages = len(reader.pages)

    # Get pages around the break point
    # We want: break_page and break_page + 1 (the two pages on either side of the break)
    pages_to_check = []
    if break_page >= 1:
        pages_to_check.append(break_page)
    if break_page + 1 <= total_pages:
        pages_to_check.append(break_page + 1)

    if len(pages_to_check) < 2:
        return {
            "confirmed": None,
            "confidence": 0,
            "reason": "Not enough pages to verify"
        }

    # Convert pages to images
    try:
        images = convert_from_path(
            pdf_path,
            first_page=pages_to_check[0],
            last_page=pages_to_check[-1],
            dpi=dpi
        )
    except Exception as e:
        return {
            "confirmed": None,
            "confidence": 0,
            "reason": f"Image conversion failed (is poppler installed?): {e}"
        }

    # Convert images to base64
    image_contents = []
    for i, (page_num, img) in enumerate(zip(pages_to_check, images)):
        # Convert to JPEG bytes
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        img_base64 = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

        image_contents.append({
            "type": "text",
            "text": f"Page {page_num}:"
        })
        image_contents.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": img_base64
            }
        })

    # Add the question
    image_contents.append({
        "type": "text",
        "text": f"""Looking at these two consecutive pages from a PDF, determine if there is a DOCUMENT BREAK between them.

A document break means these are from TWO DIFFERENT DOCUMENTS that were combined into one PDF - not just a new section within the same document.

Look for visual clues:
- Different letterheads or logos
- Different document types (motion vs exhibit, letter vs court filing)
- Page numbering reset (page 1 appears on second image)
- Completely different formatting/layout
- Exhibit cover sheets

Respond in JSON:
{{
  "is_document_break": true/false,
  "confidence": <0-100>,
  "reason": "<explanation of what you see>"
}}"""
    })

    response = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": image_contents}]
    )

    response_text = response.content[0].text

    try:
        start = response_text.find('{')
        end = response_text.rfind('}') + 1
        if start >= 0 and end > start:
            data = json.loads(response_text[start:end])
            return {
                "confirmed": data.get("is_document_break", None),
                "confidence": data.get("confidence", 0),
                "reason": data.get("reason", "")
            }
    except json.JSONDecodeError:
        pass

    return {
        "confirmed": None,
        "confidence": 0,
        "reason": f"Could not parse response: {response_text[:200]}"
    }


def detect_document_breaks(
    pdf_path: str,
    api_key: Optional[str] = None,
    window_size: int = 5,
    step_size: int = 2,
    text_threshold: float = 50.0,
    verify_with_images: bool = True,
    model: str = "claude-sonnet-4-5-20250929",
    verbose: bool = True
) -> dict:
    """Main function to detect document breaks in a PDF.

    Args:
        pdf_path: Path to the PDF file
        api_key: Anthropic API key (uses ANTHROPIC_API_KEY env var if not provided)
        window_size: Number of pages in each analysis window
        step_size: How many pages to advance between windows
        text_threshold: Minimum avg_likelihood to trigger image verification
        verify_with_images: Whether to verify high-confidence breaks with images
        model: Claude model to use
        verbose: Print progress messages

    Returns:
        Dict with detection results
    """
    client = Anthropic(api_key=api_key) if api_key else Anthropic()

    if verbose:
        print(f"Processing: {pdf_path}")

    # Stage 1: Extract text
    if verbose:
        print("Stage 1: Extracting text from pages...")
    pages = extract_text_by_page(pdf_path)
    total_pages = len(pages)
    if verbose:
        print(f"  Found {total_pages} pages")

    # Always mark page 1 as a document start
    results = {
        "pdf_path": str(Path(pdf_path).resolve()),
        "total_pages": total_pages,
        "breaks": [{"page": 1, "type": "start", "confidence": 100, "reason": "First page of PDF"}]
    }

    if total_pages < 2:
        return results

    # Stage 2: Sliding window text analysis
    if verbose:
        print("Stage 2: Running sliding window LLM analysis...")
    assessments = sliding_window_analysis(
        client, pages, window_size, step_size, model
    )

    aggregated = aggregate_assessments(assessments, total_pages)
    if verbose:
        print(f"  Found {len(aggregated)} candidate break points")

    # Stage 3: Filter and optionally verify with images
    if verbose:
        print(f"Stage 3: Filtering candidates (threshold: {text_threshold})...")

    candidates_above_threshold = [
        a for a in aggregated if a["avg_likelihood"] >= text_threshold
    ]

    if verbose:
        print(f"  {len(candidates_above_threshold)} candidates above threshold")

    for candidate in candidates_above_threshold:
        break_info = {
            "page": candidate["page"],
            "type": "detected",
            "text_likelihood": candidate["avg_likelihood"],
            "text_reasons": candidate["reasons"]
        }

        if verify_with_images and HAS_PDF2IMAGE:
            if verbose:
                print(f"  Verifying break after page {candidate['page']} with images...")

            verification = verify_break_with_images(
                client, pdf_path, candidate["page"], model
            )

            break_info["image_verified"] = verification["confirmed"]
            break_info["image_confidence"] = verification["confidence"]
            break_info["image_reason"] = verification["reason"]

            # Set final confidence based on both stages
            if verification["confirmed"]:
                break_info["confidence"] = (
                    candidate["avg_likelihood"] + verification["confidence"]
                ) / 2
            elif verification["confirmed"] is False:
                break_info["confidence"] = candidate["avg_likelihood"] * 0.3
            else:
                break_info["confidence"] = candidate["avg_likelihood"]
        else:
            break_info["confidence"] = candidate["avg_likelihood"]
            if not HAS_PDF2IMAGE:
                break_info["image_verified"] = None
                break_info["note"] = "Image verification skipped (pdf2image not installed)"

        results["breaks"].append(break_info)

    # Also include lower-confidence candidates for reference
    results["other_candidates"] = [
        {
            "page": a["page"],
            "avg_likelihood": a["avg_likelihood"],
            "reasons": a["reasons"]
        }
        for a in aggregated if a["avg_likelihood"] < text_threshold
    ]

    # Sort breaks by page number
    results["breaks"].sort(key=lambda x: x["page"])

    if verbose:
        print(f"Done. Found {len(results['breaks'])} document breaks.")

    return results


def main():
    """CLI entry point for testing."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Detect document breaks in PDFs using LLM analysis"
    )
    parser.add_argument("pdf_path", help="Path to PDF file")
    parser.add_argument("--window-size", type=int, default=5,
                        help="Sliding window size (default: 5)")
    parser.add_argument("--step-size", type=int, default=2,
                        help="Step size between windows (default: 2)")
    parser.add_argument("--threshold", type=float, default=50.0,
                        help="Likelihood threshold for image verification (default: 50)")
    parser.add_argument("--no-images", action="store_true",
                        help="Skip image verification")
    parser.add_argument("--model", default="claude-sonnet-4-5-20250929",
                        help="Claude model to use")
    parser.add_argument("--output", "-o", help="Output JSON file path")

    args = parser.parse_args()

    results = detect_document_breaks(
        args.pdf_path,
        window_size=args.window_size,
        step_size=args.step_size,
        text_threshold=args.threshold,
        verify_with_images=not args.no_images,
        model=args.model,
        verbose=True
    )

    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"Results written to {args.output}")
    else:
        print("\n" + "=" * 60)
        print("RESULTS")
        print("=" * 60)
        print(f"PDF: {results['pdf_path']}")
        print(f"Total pages: {results['total_pages']}")
        print(f"\nDocument breaks:")
        for brk in results["breaks"]:
            conf = brk.get("confidence", "N/A")
            verified = brk.get("image_verified", "N/A")
            print(f"  Page {brk['page']}: confidence={conf}, image_verified={verified}")
            if "image_reason" in brk:
                print(f"    Reason: {brk['image_reason'][:100]}")


if __name__ == "__main__":
    main()
