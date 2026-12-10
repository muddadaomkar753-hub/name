import hashlib
import os
import secrets
from io import BytesIO
from PIL import Image

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}:{dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored salt:hash string."""
    try:
        salt_hex, dk_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return secrets.compare_digest(actual, expected)
    except Exception:
        return False


def validate_image_bytes(data: bytes, filename: str) -> dict:
    """Validate uploaded image size, extension, and actual image integrity via PIL."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported image extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    if len(data) > MAX_IMAGE_SIZE_BYTES:
        raise ValueError(f"Image exceeds maximum size of {MAX_IMAGE_SIZE_BYTES // (1024 * 1024)} MB.")
    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
        with Image.open(BytesIO(data)) as img:
            width, height = img.size
            fmt = img.format
        return {"valid": True, "width": width, "height": height, "format": fmt, "size_bytes": len(data)}
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc


def sanitize_public_item(item: dict) -> dict:
    """Strip private ownership clues and personal contact details from public item responses."""
    sanitized = dict(item)
    sanitized.pop("private_clue", None)
    sanitized.pop("reporter_email", None)
    sanitized.pop("reporter_phone", None)
    return sanitized
