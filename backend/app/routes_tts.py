"""Proxy to the optional local TTS service (tts/service.py). Free, no API key. 503 when the service is not running."""
import os

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from .core import current_user
from .models import User

router = APIRouter(prefix="/tts")
TTS_URL = os.getenv("TTS_URL", "http://localhost:8001")


class In(BaseModel):
    lang: str = Field(min_length=2, max_length=4)
    text: str = Field(min_length=1, max_length=400)


@router.get("/languages")
def languages():
    try:
        r = httpx.get(TTS_URL + "/health", timeout=2)
        return {"available": True, "languages": r.json().get("languages", [])}
    except Exception:
        return {"available": False, "languages": []}


@router.post("")
def speak(body: In, u: User = Depends(current_user)):
    try:
        r = httpx.post(TTS_URL + "/tts", json=body.model_dump(), timeout=90)
    except Exception:
        raise HTTPException(503, "Speech output service is not running")
    if r.status_code != 200:
        raise HTTPException(r.status_code if r.status_code in (404, 422) else 502, "No local voice for this language")
    return Response(r.content, media_type="audio/wav")
