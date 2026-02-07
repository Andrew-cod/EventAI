import uuid
import hashlib
from datetime import datetime, timezone


def generate_share_hash() -> str:
    """Generate a unique hash for shareable event links."""
    raw = f"{uuid.uuid4()}{datetime.now(timezone.utc).isoformat()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def generate_unique_filename(original: str) -> str:
    """Generate a unique filename preserving the extension."""
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else "jpg"
    return f"{uuid.uuid4().hex}.{ext}"


def validate_image_file(filename: str, size: int, max_size: int, allowed: set) -> str | None:
    """Validate image file. Returns error string or None if valid."""
    if "." not in filename:
        return "File must have an extension"
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        return f"File type '.{ext}' not allowed. Use: {', '.join(allowed)}"
    if size > max_size:
        mb = max_size / (1024 * 1024)
        return f"File too large. Maximum size is {mb:.0f}MB"
    return None
