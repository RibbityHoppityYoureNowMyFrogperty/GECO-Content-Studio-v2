"""Image generation: Pollinations (free, no key), Hugging Face as backup, a saved image as last resort."""
import io
import random
from pathlib import Path
from urllib.parse import quote

import requests

from config import has, secret

FALLBACK_IMAGE = Path(__file__).parent / "assets" / "fallback.png"


def _pollinations(prompt: str) -> bytes:
    url = f"https://image.pollinations.ai/prompt/{quote(prompt)}"
    params = {"width": 1024, "height": 1024, "nologo": "true", "model": "flux",
              "seed": random.randint(1, 999_999)}
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    if not r.headers.get("content-type", "").startswith("image/"):
        raise RuntimeError("Pollinations did not return an image.")
    return r.content


def _huggingface(prompt: str) -> bytes:
    from huggingface_hub import InferenceClient

    client = InferenceClient(api_key=secret("HF_TOKEN"))
    image = client.text_to_image(prompt, model=secret("HF_IMAGE_MODEL"))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def generate_image(prompt: str, demo: bool = False) -> tuple[bytes, str]:
    """Return (PNG/JPEG bytes, source name). Never raises: falls back to the saved image."""
    if not demo:
        try:
            return _pollinations(prompt), "Pollinations"
        except Exception:
            pass
        if has("HF_TOKEN"):
            try:
                return _huggingface(prompt), "Hugging Face"
            except Exception:
                pass
    return FALLBACK_IMAGE.read_bytes(), "Saved fallback image"
