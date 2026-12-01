"""Synthesises the narration for every scene (free Microsoft neural voice via edge-tts) and writes durations.json + captions.json."""
import asyncio, json, re, subprocess
from pathlib import Path

import edge_tts
from scenes import SCENES, VOICE, RATE

ROOT = Path(__file__).resolve().parent
AUD = ROOT / "out" / "audio"
AUD.mkdir(parents=True, exist_ok=True)

CAPTION_FIX = [("Next dot J S", "Next.js"), ("Fast A P I", "FastAPI"), ("Postgre S Q L", "PostgreSQL"), ("A P I", "API"), ("S M S", "SMS"), ("K Y C", "KYC"),
               ("U C I", "UCI"), ("R O C A U C", "ROC-AUC"), ("C S V", "CSV"), ("S Q L", "SQL"), ("A I", "AI"), ("Q L", "QL")]


def caption_text(t: str) -> str:
    for a, b in CAPTION_FIX:
        t = t.replace(a, b)
    return t


def dur(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)], capture_output=True, text=True).stdout
    return float(out.strip())


async def main():
    durs, caps = {}, {}
    for s in SCENES:
        f = AUD / f"{s['id']}.mp3"
        if not f.exists():
            await edge_tts.Communicate(s["narration"], VOICE, rate=RATE).save(str(f))
        durs[s["id"]] = round(dur(f), 2)
        caps[s["id"]] = caption_text(s["narration"])
        print(s["id"], durs[s["id"]])
    (ROOT / "out" / "durations.json").write_text(json.dumps(durs, indent=1), encoding="utf-8")
    (ROOT / "out" / "captions.json").write_text(json.dumps(caps, indent=1), encoding="utf-8")
    print("total seconds", round(sum(durs.values()), 1))


asyncio.run(main())
