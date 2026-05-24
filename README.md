# 📚 Shelfie — Inventory Your Bookshelf with a Photo

**Shelfie** uses Google's Gemma 4 to identify every book on your shelf from a single photo, then generates a full catalog with ratings, descriptions, and personalized reading recommendations.

**🏗️ Built for the [Gemma 4 Challenge](https://dev.to/challenges/google-gemma-2026-05-06) on DEV Community.**

## How It Works

```
📸 Photo → 🔍 Gemma 4 E4B Vision → 📋 15-20 books detected
    → ✨ Metadata enrichment (ratings, descriptions, page counts)
    → 📊 Collection summary with genre breakdown + reading recommendations
    → 💾 Export to CSV
```

1. **Snap a photo** of your bookshelf
2. **Gemma 4 E4B** analyzes the image and identifies every book (title, author, genre)
3. **Batch enrichment** adds descriptions, Goodreads-style ratings, page counts
4. **Collection analysis** generates genre breakdown, reading suggestions, and finds your hidden gem
5. **Export** to CSV for your own records

## Try It

```bash
# Clone and run
git clone https://github.com/scastile/shelfie.git
cd shelfie
pip install Pillow

# Point it at your bookshelf photo
python3 shelfie.py ~/photos/my_bookshelf.jpg catalog.csv
```

### Requirements
- Python 3.10+
- Pillow (`pip install Pillow`)
- [LM Studio](https://lmstudio.ai/) running Gemma 4 E4B with the OpenAI-compatible server enabled (port 1234)

## Why Gemma 4 E4B?

I intentionally chose **E4B** (effective 4B parameters) over the larger 31B or 26B MoE variants:

- **Runs on consumer hardware** — E4B quantized fits in ~6GB VRAM, runs on RTX 3060-class cards or even CPU
- **Multimodal-native** — Gemma 4 E4B accepts images natively, no separate vision model needed
- **Structured output** — Gemma 4 returns clean `box_2d` coordinates and JSON natively, perfect for book detection
- **128K context** — enables batch enrichment of entire shelves in a single prompt
- **Apache 2.0** — no licensing headaches

The larger models offer marginally better accuracy but require server-grade hardware. E4B hits the sweet spot of capability vs accessibility — you don't need an H100 to digitize your library.

### Model Selection Reasoning

| Model | Params | VRAM (4-bit) | Speed | Shelfie Fit |
|-------|--------|-------------|-------|-------------|
| E2B | ~2.3B | ~1.5GB | Fast | Too small — struggles with book titles |
| **E4B** | ~4.5B | ~2.1GB | Moderate | **Sweet spot** — great vision + reasoning |
| 26B MoE | 26B/4B active | ~13GB | Fast | Overkill for this task |
| 31B Dense | 31B | ~16GB | Slow | Overkill, harder to run locally |

## Home Lab Story

Shelfie runs on my **home lab** — an Ubuntu server with Gemma 4 E4B hosted via LM Studio on a local machine (Ryzen 7 + RTX 3060). No cloud APIs, no per-token costs. Inference takes ~2 minutes per shelf, which is perfectly acceptable for a personal tool.

This is exactly the kind of app that's impractical with cloud APIs (you'd pay per-image) but trivial with local inference. Gemma 4's Apache 2.0 license means I can run it forever without watching a billing dashboard.

## Example Output

```
📸 Analyzing: my_shelf.jpg
⏱  Detection: 106s
📚 Found 16 books
  ✨ Batch 1/2 (10 books)...  ⏱ 178s
  ✨ Batch 2/2 (6 books)...   ⏱ 102s
  📊 Generating summary...    ⏱ 69s

============================================================
📚  SHELFIE CATALOG
============================================================

  1. Atomic Habits  by James Clear
     self-help  |  ⭐ 4.8  |  320pp  |  [H]
     A practical framework for building good habits...

  2. Sapiens  by Yuval Noah Harari
     history  |  ⭐ 4.6  |  449pp  |  [H]
     Chronicles the entire sweep of human history...

  ... (14 more books)

──────────────────────────────────────────────────────────
  16 books  |  6273 pages  |  ⭐ 4.4 avg
  Genres: fiction(4), non-fiction(3), technology(2), ...
  Vibe: "Intellectually stimulating and growth-oriented"

  💡 If you enjoy mind-bending concepts, dive into
     'Thinking, Fast and Slow'...
  ⭐ The Myth of Sisyphus — a profound, concise
     exploration of existential absurdity...
============================================================
💾 catalog.csv
```

## Architecture

Shelfie makes **three calls** to Gemma 4 E4B:

1. **Detection** (streaming) → Vision model scans the photo, returns JSON array of books
2. **Enrichment** (batched) → Text model adds metadata to each book in parallel batches of 10
3. **Summary** (single shot) → Text model analyzes the full catalog for patterns and recommendations

All three calls use carefully engineered prompts that leverage Gemma 4's native:
- **Multimodal input** (image + text in a single message)
- **Structured JSON output** (no regex parsing hacks needed)
- **128K context window** (batch enrichment fits entire shelves)

## Tech Stack
- **Language**: Python 3.12
- **AI**: Gemma 4 E4B via LM Studio (OpenAI-compatible API)
- **Image processing**: Pillow
- **Output**: Terminal display + CSV export

## License
MIT
