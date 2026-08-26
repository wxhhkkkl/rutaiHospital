"""Local file storage for consultation image attachments (research: local dir)."""
import uuid
from pathlib import Path

from fastapi import HTTPException

UPLOAD_DIR = Path("uploads")
ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB


def save_image(data: bytes, filename: str) -> str:
    """Persist an image locally and return its storage path. Raises 422 on invalid input."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(status_code=422, detail="不支持的图片格式")
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=422, detail="图片超过大小限制 (10MB)")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return f"uploads/{name}"
