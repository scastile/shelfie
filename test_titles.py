"""Quick detection test - titles only, compact."""
import sys, time, json
sys.path.insert(0, '/opt/projects/shelfie')
from shelfie_client import encode_image, call_gemma, extract_json

# Ultra-compact: just titles, one per line, then we parse
PROMPT = """Look at this bookshelf photo. List ONLY the book titles you can clearly read on the spines. One title per line. If you can't read any titles clearly, respond with: NONE"""

img_path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/test_shelf.jpg'
img = encode_image(img_path, max_size=400)
print(f"Image: {img_path}, payload: {len(img)} chars")

t = time.time()
raw = call_gemma(
    [{'role':'user','content':[
        {'type':'image_url','image_url':{'url':img}},
        {'type':'text','text':PROMPT}
    ]}],
    max_tokens=256, temperature=0.1,
)
elapsed = time.time()-t
print(f"Time: {elapsed:.1f}s")
print(f"Raw response:\n{raw}")
