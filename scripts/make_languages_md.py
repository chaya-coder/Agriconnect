"""Generate LANGUAGES.md from facts, not claims.
UI text      : counted from frontend/src/locales/<code>.json (+ _report.json for rejected strings); checked by the E7 test.
Voice input  : browser Web Speech API tag present => 'available, untested' (recorded audio cannot be automated here);
               no tag => 'unavailable'.  The agent's voice WIRING is tested in E6 with a stubbed recogniser only.
Voice output : 'tested' only where this machine's Chrome actually listed a voice (probed 30 Nov 2026) or a local TTS model produced audio."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOC = ROOT / "frontend" / "src" / "locales"
LANGS = [("en", "English", "en-IN"), ("as", "Assamese", "as-IN"), ("bn", "Bengali", "bn-IN"), ("brx", "Bodo", None), ("doi", "Dogri", None), ("gu", "Gujarati", "gu-IN"),
         ("hi", "Hindi", "hi-IN"), ("kn", "Kannada", "kn-IN"), ("ks", "Kashmiri", None), ("kok", "Konkani", None), ("mai", "Maithili", None), ("ml", "Malayalam", "ml-IN"),
         ("mni", "Manipuri (Meitei)", None), ("mr", "Marathi", "mr-IN"), ("ne", "Nepali", "ne-NP"), ("or", "Odia", "or-IN"), ("pa", "Punjabi", "pa-IN"), ("sa", "Sanskrit", None),
         ("sat", "Santali", None), ("sd", "Sindhi", None), ("ta", "Tamil", "ta-IN"), ("te", "Telugu", "te-IN"), ("ur", "Urdu", "ur-IN")]
BROWSER_TTS = {"en": "tested (Microsoft/Google en-IN voices listed by Chrome)", "hi": "tested (Google हिन्दी network voice listed by Chrome)"}
LOCAL_TTS = {"kn": "tested: local MMS-TTS produced a valid 9.3 s WAV through /api/tts (intelligibility must be judged by ear: docs/evidence/kn_tts_sample.wav)"}
SRC = json.loads((LOC / "_source.json").read_text(encoding="utf-8"))
REPORT = json.loads((LOC / "_report.json").read_text(encoding="utf-8")) if (LOC / "_report.json").exists() else {}
OVERRIDES = json.loads((LOC / "_overrides.json").read_text(encoding="utf-8"))


def main():
    rows, gaps = [], []
    for code, name, tag in LANGS:
        if code == "en":
            ui = "reviewed (source language)"
        else:
            p = LOC / f"{code}.json"
            n = len(json.loads(p.read_text(encoding="utf-8"))) if p.exists() else 0
            if n == 0:
                ui = "**unavailable** — no free machine-translation model; English fallback + banner"
                gaps.append(f"{name}: UI text")
            else:
                hand = len(OVERRIDES.get(code, {}))
                ui = f"tested (E7): {n}/{len(SRC)} strings, machine-translated, **unreviewed**" + (f"; {hand} core strings hand-corrected (not native-reviewed)" if hand else "")
        vin = "available, **untested** with recorded audio (browser recogniser, tag " + tag + ")" if tag else "**unavailable** (no browser speech-recognition tag)"
        if not tag:
            gaps.append(f"{name}: voice input")
        vout = BROWSER_TTS.get(code) or LOCAL_TTS.get(code)
        if not vout:
            vout = "**unavailable** on the test machine (no browser voice, no local model); text shown with a notice"
            gaps.append(f"{name}: voice output")
        rows.append(f"| {name} (`{code}`) | {ui} | {vin} | {vout} |")
    doc = ["# Languages and voice — what is actually tested", "",
           "All 22 scheduled languages plus English are **selectable** in the UI. This file says, per language and capability, whether it is **tested**, **available but untested**, or **unavailable**, and with what provider. Nothing here is a claim of full support.", "",
           "Providers (all free, no API keys): UI translation = Meta NLLB-200 (distilled 600M) run locally + a few hand-corrected strings; voice input = the browser's Web Speech API (Chrome sends audio to Google's recogniser; needs internet); voice output = browser voices, plus a local Meta MMS-TTS model for Kannada.", "",
           "| Language | UI text | Voice input | Voice output |", "|---|---|---|---|", *rows, "",
           "## Gaps against the “all 22 languages” requirement (stated openly)", "", *[f"- {g}" for g in gaps], "",
           "## How this was checked", "",
           "- **UI text**: `frontend/e2e/languages.spec.ts` (E7) loads every language at 360 px on six screens and checks `lang`/`dir` attributes, script font, no horizontal overflow, native-script text on the dashboard, placeholders preserved, and the honest fallback banner for languages without a model. Right-to-left (Kashmiri, Sindhi, Urdu) uses logical CSS properties. Fonts: Noto families per script, including Ol Chiki and Meetei Mayek.",
           "- **Voice wiring** (transcript shown → low confidence asks again → confident result sent): E6 with a *stubbed* recogniser. **Real recorded-audio recognition was not automated** — it needs a human with a microphone in Chrome; record each manual check below.",
           "- **Voice output**: browser voices were listed on 30 Nov 2026 (Chrome 158, Windows): English (en-IN/en-US) and Hindi (hi-IN) are the only Indian-language voices. Other languages fall back to the local service (Kannada) or to text.", "",
           "## Manual voice checks (fill in by hand before the demo)", "", "| Language | Date | Browser | Spoken phrase | Heard correctly? |", "|---|---|---|---|---|",
           "| Kannada | | | | |", "| Hindi | | | | |", "| English | | | | |", "",
           "Machine translations can be wrong (for example NLLB rendered “Place bid” as “location bid” in Kannada before correction). A native speaker should review before any real deployment."]
    (ROOT / "LANGUAGES.md").write_text("\n".join(doc), encoding="utf-8")
    print("LANGUAGES.md written;", len(gaps), "gaps listed")


if __name__ == "__main__":
    main()
