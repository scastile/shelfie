"""
Shelfie client — v4 (with streaming support)
"""

import json
import re
import base64
import urllib.request
from pathlib import Path

LM_STUDIO_URL = "http://10.0.0.239:1234/v1"
MODEL_ID = "gemma-4-e4b-uncensored-hauhaucs-aggressive"


def encode_image(image_path: str, max_size: int = 400) -> str:
    from PIL import Image
    import io
    img = Image.open(image_path)
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        img = img.resize((int(img.size[0]*ratio), int(img.size[1]*ratio)), Image.LANCZOS)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=65)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"


def call_gemma(messages: list, max_tokens: int = 512, temperature: float = 0.1) -> str:
    """Non-streaming call. Use for enrichment where completion is needed."""
    payload = json.dumps({
        "model": MODEL_ID,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode()

    req = urllib.request.Request(
        f"{LM_STUDIO_URL}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"]


def call_gemma_stream(messages: list, max_tokens: int = 1024, temperature: float = 0.1) -> str:
    """Streaming call — returns the full accumulated text.
    More reliable for large responses since each chunk comes through independently."""
    payload = json.dumps({
        "model": MODEL_ID,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }).encode()

    req = urllib.request.Request(
        f"{LM_STUDIO_URL}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    full_text = []
    with urllib.request.urlopen(req, timeout=600) as resp:
        for line in resp:
            line = line.decode("utf-8").strip()
            if not line or not line.startswith("data: "):
                continue
            data_str = line[6:]
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
                delta = chunk["choices"][0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    full_text.append(content)
            except (json.JSONDecodeError, KeyError, IndexError):
                continue

    return "".join(full_text)


def extract_json(text: str):
    """Robust JSON extraction — handles truncated arrays gracefully."""
    import re
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    fence = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if fence:
        try:
            return json.loads(fence.group(1))
        except json.JSONDecodeError:
            pass

    # Try to extract truncated JSON array — close it and parse
    array_match = re.search(r"\[[\s\S]*", text)
    if array_match:
        arr_text = array_match.group(0)
        # Try progressively truncating at each complete object
        for i in range(len(arr_text), 0, -1):
            if arr_text[i-1] == "}":
                try:
                    candidate = arr_text[:i] + "\n]"
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    continue

    # Try object
    obj_match = re.search(r"\{[\s\S]*", text)
    if obj_match:
        obj_text = obj_match.group(0)
        for i in range(len(obj_text), 0, -1):
            if obj_text[i-1] == "}":
                try:
                    return json.loads(obj_text[:i+1])
                except json.JSONDecodeError:
                    continue

    raise ValueError(f"No JSON found:\n{text[:300]}")
