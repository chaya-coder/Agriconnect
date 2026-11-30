"""Optional local text-to-speech service (free, no API key): Meta MMS-TTS (VITS) models run on CPU.
Run in an environment that has torch + transformers:   uvicorn service:app --port 8001
The main backend proxies /api/tts to this service. If it is not running, the app says speech output is unavailable.
Model licence: CC-BY-NC 4.0 (Meta, 'Scaling Speech Technology to 1,000+ Languages'). Currently enabled: Kannada only."""
import io
import wave

import numpy as np
import torch
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from transformers import AutoTokenizer, VitsModel

MODELS = {"kn": "facebook/mms-tts-kan"}  # add more language codes here if more voices are approved/downloaded
_cache: dict = {}
app = FastAPI(title="AgriConnect local TTS")
torch.set_num_threads(2)


class In(BaseModel):
    lang: str
    text: str = Field(min_length=1, max_length=400)


def get(lang: str):
    if lang not in MODELS:
        raise HTTPException(404, f"No local voice for '{lang}'")
    if lang not in _cache:
        _cache[lang] = (AutoTokenizer.from_pretrained(MODELS[lang]), VitsModel.from_pretrained(MODELS[lang]).eval())
    return _cache[lang]


@app.get("/health")
def health():
    return {"ok": True, "languages": list(MODELS)}


@app.post("/tts")
def tts(body: In):
    tok, model = get(body.lang)
    inputs = tok(body.text, return_tensors="pt")
    with torch.inference_mode():
        wav = model(**inputs).waveform[0].numpy()
    pcm = (np.clip(wav, -1, 1) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(model.config.sampling_rate); w.writeframes(pcm.tobytes())
    return Response(buf.getvalue(), media_type="audio/wav")
