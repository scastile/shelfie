"""
Shelfie — Inventory Your Bookshelf with a Photo
Gemma 4 Challenge: Build with Gemma 4 submission
"""

import json
import time
import csv
from pathlib import Path
from shelfie_client import call_gemma, call_gemma_stream, encode_image, extract_json

# ─── Prompts ────────────────────────────────────────────────────────────────

DETECT_PROMPT = """Look at this bookshelf photo. For each book with a readable spine, extract:
- title (exact or best guess)
- author (best guess ok)
- genre: fiction/non-fiction/science/technology/history/philosophy/business/self-help/art/poetry/fantasy/sci-fi/mystery/biography/children/reference/other
- confidence: H/M/L

Return ONLY a compact JSON array:
[{"t":"Clean Code","a":"Robert Martin","g":"technology","c":"H"}]

Use short keys. Only include books you can actually read."""


ENRICH_PROMPT = """For each book below, add these fields (keep existing fields unchanged):
- description (1 sentence about the book)
- avg_rating (out of 5, number only)
- page_count (number only)
- year_published (number only)
- good_for (short phrase: who'd enjoy this?)

Books:
{books}

Return ONLY a JSON array with ALL fields (original + new). Keep the genre field as-is."""


SUMMARY_PROMPT = """Analyze this book catalog. Return a JSON object with:
- total_books: number
- genre_breakdown: object with genre names as keys and counts as values (e.g. {"fiction": 3, "technology": 2})
- top_genres: array of top 3 genres by count
- avg_rating: average rating across all books (1 decimal place)
- total_pages: sum of all page counts
- reading_suggestion: 2-3 sentences recommending what this person should read next based on their collection
- hidden_gem: 1-2 sentences about the most interesting or standout book
- collection_vibe: one short phrase describing this collection's personality

Catalog:
{books}

Return ONLY a JSON object. No explanation."""


def normalize_book(b: dict) -> dict:
    """Normalize short keys to full names."""
    return {
        "title": b.get("t", b.get("title", "Unknown")),
        "author": b.get("a", b.get("author", "Unknown")),
        "genre": b.get("g", b.get("genre", "other")),
        "confidence": b.get("c", b.get("confidence", "M")),
    }


# ─── Pipeline ───────────────────────────────────────────────────────────────

def detect_books(image_path: str, max_tokens: int = 1024) -> list[dict]:
    """Detect books using streaming to handle large responses."""
    print(f"📸 Analyzing: {Path(image_path).name}")
    img = encode_image(image_path, max_size=400)

    t = time.time()
    raw = call_gemma_stream(
        [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": img}},
            {"type": "text", "text": DETECT_PROMPT},
        ]}],
        max_tokens=max_tokens,
        temperature=0.1,
    )
    elapsed = time.time() - t
    print(f"⏱  Detection: {elapsed:.1f}s")

    data = extract_json(raw)
    if not isinstance(data, list):
        data = [data] if isinstance(data, dict) else []

    books = [normalize_book(b) for b in data]
    # Clean up genre values
    valid_genres = {"fiction","non-fiction","science","technology","history","philosophy","business","self-help","art","poetry","fantasy","sci-fi","mystery","biography","children","reference","other"}
    for b in books:
        g = b["genre"].lower().strip()
        if g not in valid_genres:
            # Try to match
            matched = False
            for vg in valid_genres:
                if vg in g or g in vg:
                    b["genre"] = vg
                    matched = True
                    break
            if not matched:
                b["genre"] = "other"

    print(f"📚 Found {len(books)} books")
    return books


def enrich_catalog(books: list[dict], batch_size: int = 10) -> tuple:
    """Enrich books with metadata + generate summary."""
    enriched = []
    batches = (len(books) + batch_size - 1) // batch_size

    for i in range(batches):
        batch = books[i * batch_size:(i + 1) * batch_size]
        print(f"  ✨ Batch {i+1}/{batches} ({len(batch)} books)...")
        t = time.time()
        raw = call_gemma(
            [{"role": "user", "content": ENRICH_PROMPT.format(books=json.dumps(batch))}],
            max_tokens=2048,
            temperature=0.2,
        )
        result = extract_json(raw)
        if isinstance(result, list):
            enriched.extend(result)
        else:
            enriched.extend(batch)
        print(f"    ⏱ {time.time()-t:.1f}s")

    print("  📊 Generating summary...")
    t = time.time()
    raw = call_gemma(
        [{"role": "user", "content": SUMMARY_PROMPT.format(books=json.dumps(enriched))}],
        max_tokens=512,
        temperature=0.3,
    )
    summary = extract_json(raw) if raw else {}
    print(f"    ⏱ {time.time()-t:.1f}s")

    return enriched, summary


# ─── Output ─────────────────────────────────────────────────────────────────

def print_catalog(books: list[dict], summary: dict):
    if not books:
        print("No books found."); return

    print("\n" + "=" * 60)
    print("📚  SHELFIE CATALOG")
    print("=" * 60)

    for i, b in enumerate(books, 1):
        print(f"\n  {i}. {b.get('title', '?')}  by {b.get('author', '?')}")
        print(f"     {b.get('genre', '?')}  |  ⭐ {b.get('avg_rating', '?')}  |  {b.get('page_count', '?')}pp  |  [{b.get('confidence', '?')}]")
        desc = b.get("description", "")
        if desc:
            print(f"     {desc[:110]}{'...' if len(desc) > 110 else ''}")

    if summary:
        print(f"\n{'─' * 60}")
        print(f"  {summary.get('total_books', len(books))} books  |  {summary.get('total_pages', '?')} pages  |  ⭐ {summary.get('avg_rating', '?')} avg")
        gd = summary.get("genre_breakdown", {})
        if gd:
            print(f"  Genres: {', '.join(f'{g}({c})' for g, c in sorted(gd.items(), key=lambda x: -x[1]))}")
        if summary.get("collection_vibe"):
            print(f"  Vibe: \"{summary['collection_vibe']}\"")
        if summary.get("reading_suggestion"):
            print(f"\n  💡 {summary['reading_suggestion']}")
        if summary.get("hidden_gem"):
            print(f"  ⭐ {summary['hidden_gem']}")

    print("\n" + "=" * 60)


def export_csv(books: list[dict], path: str):
    if not books: return
    fields = list({k for b in books for k in b})
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for b in books:
            w.writerow(b)
    print(f"💾 {path}")


def process_shelf(image_path: str, output_csv: str | None = None):
    books = detect_books(image_path)
    if not books:
        print("❌ No books detected. Try a clearer photo.")
        return [], {}
    enriched, summary = enrich_catalog(books)
    print_catalog(enriched, summary)
    if output_csv:
        export_csv(enriched, output_csv)
    return enriched, summary


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 shelfie.py <image> [output.csv]")
        sys.exit(1)

    image = sys.argv[1]
    csv_out = None
    for arg in sys.argv[2:]:
        if arg.endswith(".csv"):
            csv_out = arg

    process_shelf(image, csv_out)
