import base64
import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any, Dict, Optional
from PIL import Image


def _estimate_dominant_color(img: Image.Image) -> str:
    """Estimate a simple human-readable color name from average RGB values."""
    small = img.convert("RGB").resize((32, 32))
    pixels = list(small.getdata())
    r = sum(p[0] for p in pixels) / len(pixels)
    g = sum(p[1] for p in pixels) / len(pixels)
    b = sum(p[2] for p in pixels) / len(pixels)

    if r < 60 and g < 60 and b < 60:
        return "Black / Dark Charcoal"
    if r > 200 and g > 200 and b > 200:
        return "White / Light"
    if r > g + 40 and r > b + 40:
        return "Red / Brown"
    if b > r + 30 and b > g + 20:
        return "Blue / Navy"
    if g > r + 25 and g > b + 25:
        return "Green"
    if abs(r - g) < 25 and abs(g - b) < 25:
        return "Gray / Neutral"
    return "Mixed / Multicolor"


def analyze_image(image_path: Optional[str], item_hint: Optional[str] = None) -> Dict[str, Any]:
    """
    Agent 1: Image Detective.
    Uses Gemini Vision API when GEMINI_API_KEY is configured.
    Otherwise activates transparent fallback mode using PIL metadata only.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not image_path or not Path(image_path).exists():
        return {
            "agent": "Image Detective",
            "ai_available": False,
            "mode": "no_image",
            "object_type": "Unknown (no image provided)",
            "color": "Unknown",
            "shape": "Unknown",
            "material": "Unknown",
            "visible_features": [],
            "image_description": "No image file was provided for visual inspection.",
            "unavailable_features": [
                "Gemini Vision object recognition",
                "Visual feature extraction",
                "Semantic image similarity",
            ],
        }

    with Image.open(image_path) as img:
        width, height = img.size
        fmt = img.format or "UNKNOWN"
        dominant_color = _estimate_dominant_color(img)

    if api_key:
        try:
            raw_bytes = Path(image_path).read_bytes()
            b64_data = base64.b64encode(raw_bytes).decode("utf-8")
            mime = "image/png" if fmt.upper() == "PNG" else "image/jpeg"
            prompt = (
                "You are an AI Lost & Found Image Detective. Analyze this item image and return ONLY valid JSON "
                "with keys: object_type, color, shape, material, visible_features (list of strings), image_description."
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": mime, "data": b64_data}},
                        ]
                    }
                ]
            }
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={api_key}"
            )
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
            if text.startswith("```"):
                text = text.strip("`").replace("json\n", "", 1).strip()
            parsed = json.loads(text)
            return {
                "agent": "Image Detective",
                "ai_available": True,
                "mode": "gemini_vision",
                "object_type": parsed.get("object_type", "Unidentified"),
                "color": parsed.get("color", dominant_color),
                "shape": parsed.get("shape", "Standard"),
                "material": parsed.get("material", "Unknown"),
                "visible_features": parsed.get("visible_features", []),
                "image_description": parsed.get("image_description", ""),
                "metadata": {"width": width, "height": height, "format": fmt},
                "unavailable_features": [],
            }
        except Exception as exc:
            fallback_reason = f"Gemini Vision API call failed ({exc}); switched to transparent fallback."
    else:
        fallback_reason = "GEMINI_API_KEY is not configured; activated transparent metadata fallback."

    return {
        "agent": "Image Detective",
        "ai_available": False,
        "mode": "fallback_metadata_only",
        "fallback_reason": fallback_reason,
        "object_type": f"Unverified ({item_hint or 'image uploaded'})",
        "color": dominant_color,
        "shape": f"Aspect {width}x{height}",
        "material": "Unavailable without Vision AI",
        "visible_features": [
            f"Image format: {fmt}",
            f"Resolution: {width}x{height}px",
            f"Estimated dominant tone: {dominant_color}",
        ],
        "image_description": (
            f"Metadata-only inspection of {fmt} image ({width}x{height}px, dominant tone: {dominant_color}). "
            "Visual object recognition is disabled in fallback mode."
        ),
        "metadata": {"width": width, "height": height, "format": fmt},
        "unavailable_features": [
            "Gemini Vision object recognition",
            "Material & fine-grained defect detection",
            "Semantic visual similarity",
        ],
    }
