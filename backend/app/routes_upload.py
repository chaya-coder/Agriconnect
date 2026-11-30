"""Image upload for listings. Free, local disk storage. Validates size and real image signatures."""
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from .core import current_user, rate_limit
from .models import User

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
router = APIRouter()
MAGIC = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png", b"RIFF": "webp"}


@router.post("/uploads")
async def upload(file: UploadFile = File(...), u: User = Depends(current_user)):
    if u.role not in ("farmer", "company", "admin"):
        raise HTTPException(403, "Only farmers and companies can upload images")
    rate_limit(f"upload:{u.id}", 30, 3600, "Upload limit reached (30 images per hour)")
    data = await file.read(3_000_001)
    if len(data) > 3_000_000:
        raise HTTPException(413, "Image must be under 3 MB")
    ext = next((e for m, e in MAGIC.items() if data.startswith(m)), None)
    if ext == "webp" and data[8:12] != b"WEBP":
        ext = None
    if not ext:
        raise HTTPException(415, "Only JPG, PNG or WebP images are allowed")
    name = f"{secrets.token_hex(12)}.{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return {"url": f"/uploads/{name}"}
