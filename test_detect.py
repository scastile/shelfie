"""Quick detection test with debug output."""
import sys, time, json
sys.path.insert(0, '/opt/projects/shelfie')
from shelfie_client import encode_image, call_gemma, extract_json

PROMPT = """Analyze this bookshelf photo. For each book with a readable spine, extract: title, author (best guess ok), genre (one word).

Return a JSON array: [{"title":"Clean Code","author":"Robert Martin","genre":"technology"}]

Only include books where you can read the title. Return [] if none are clearly readable."""

for img_path in sys.argv[1:]:
    print(f"\n{'='*50}")
    print(f"Testing: {img_path}")
    img = encode_image(img_path, max_size=400)
    print(f"Payload: {len(img)} chars")

    for mt in [256, 512]:
        print(f"\n  max_tokens={mt}:")
        t = time.time()
        try:
            raw = call_gemma(
                [{'role':'user','content':[
                    {'type':'image_url','image_url':{'url':img}},
                    {'type':'text','text':PROMPT}
                ]}],
                max_tokens=mt, temperature=0.1,
            )
            elapsed = time.time()-t
            print(f"    Time: {elapsed:.1f}s, raw_len={len(raw)}")
            result = extract_json(raw)
            titles = [b.get('title','?') for b in result[:8]]
            print(f"    Found {len(result)}: {titles}")
        except Exception as e:
            print(f"    ERROR: {e}")
