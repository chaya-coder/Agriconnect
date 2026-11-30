# Languages and voice — what is actually tested

All 22 scheduled languages plus English are **selectable** in the UI. This file says, per language and capability, whether it is **tested**, **available but untested**, or **unavailable**, and with what provider. Nothing here is a claim of full support.

Providers (all free, no API keys): UI translation = Meta NLLB-200 (distilled 600M) run locally + a few hand-corrected strings; voice input = the browser's Web Speech API (Chrome sends audio to Google's recogniser; needs internet); voice output = browser voices, plus a local Meta MMS-TTS model for Kannada.

| Language | UI text | Voice input | Voice output |
|---|---|---|---|
| English (`en`) | reviewed (source language) | available, **untested** with recorded audio (browser recogniser, tag en-IN) | tested (Microsoft/Google en-IN voices listed by Chrome) |
| Assamese (`as`) | tested (E7): 671/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag as-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Bengali (`bn`) | tested (E7): 665/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag bn-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Bodo (`brx`) | **unavailable** — no free machine-translation model; English fallback + banner | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Dogri (`doi`) | **unavailable** — no free machine-translation model; English fallback + banner | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Gujarati (`gu`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag gu-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Hindi (`hi`) | tested (E7): 672/672 strings, machine-translated, **unreviewed**; 94 core strings hand-corrected (not native-reviewed) | available, **untested** with recorded audio (browser recogniser, tag hi-IN) | tested (Google हिन्दी network voice listed by Chrome) |
| Kannada (`kn`) | tested (E7): 671/672 strings, machine-translated, **unreviewed**; 94 core strings hand-corrected (not native-reviewed) | available, **untested** with recorded audio (browser recogniser, tag kn-IN) | tested: local MMS-TTS produced a valid 9.3 s WAV through /api/tts (intelligibility must be judged by ear: docs/evidence/kn_tts_sample.wav) |
| Kashmiri (`ks`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Konkani (`kok`) | **unavailable** — no free machine-translation model; English fallback + banner | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Maithili (`mai`) | tested (E7): 671/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Malayalam (`ml`) | tested (E7): 670/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag ml-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Manipuri (Meitei) (`mni`) | tested (E7): 665/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Marathi (`mr`) | tested (E7): 666/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag mr-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Nepali (`ne`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag ne-NP) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Odia (`or`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag or-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Punjabi (`pa`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag pa-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Sanskrit (`sa`) | tested (E7): 667/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Santali (`sat`) | tested (E7): 524/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Sindhi (`sd`) | tested (E7): 671/672 strings, machine-translated, **unreviewed** | **unavailable** (no browser speech-recognition tag) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Tamil (`ta`) | tested (E7): 670/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag ta-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Telugu (`te`) | tested (E7): 672/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag te-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |
| Urdu (`ur`) | tested (E7): 670/672 strings, machine-translated, **unreviewed** | available, **untested** with recorded audio (browser recogniser, tag ur-IN) | **unavailable** on the test machine (no browser voice, no local model); text shown with a notice |

## Gaps against the “all 22 languages” requirement (stated openly)

- Assamese: voice output
- Bengali: voice output
- Bodo: UI text
- Bodo: voice input
- Bodo: voice output
- Dogri: UI text
- Dogri: voice input
- Dogri: voice output
- Gujarati: voice output
- Kashmiri: voice input
- Kashmiri: voice output
- Konkani: UI text
- Konkani: voice input
- Konkani: voice output
- Maithili: voice input
- Maithili: voice output
- Malayalam: voice output
- Manipuri (Meitei): voice input
- Manipuri (Meitei): voice output
- Marathi: voice output
- Nepali: voice output
- Odia: voice output
- Punjabi: voice output
- Sanskrit: voice input
- Sanskrit: voice output
- Santali: voice input
- Santali: voice output
- Sindhi: voice input
- Sindhi: voice output
- Tamil: voice output
- Telugu: voice output
- Urdu: voice output

## How this was checked

- **UI text**: `frontend/e2e/languages.spec.ts` (E7) loads every language at 360 px on six screens and checks `lang`/`dir` attributes, script font, no horizontal overflow, native-script text on the dashboard, placeholders preserved, and the honest fallback banner for languages without a model. Right-to-left (Kashmiri, Sindhi, Urdu) uses logical CSS properties. Fonts: Noto families per script, including Ol Chiki and Meetei Mayek.
- **Voice wiring** (transcript shown → low confidence asks again → confident result sent): E6 with a *stubbed* recogniser. **Real recorded-audio recognition was not automated** — it needs a human with a microphone in Chrome; record each manual check below.
- **Voice output**: browser voices were listed on 30 Nov 2026 (Chrome 158, Windows): English (en-IN/en-US) and Hindi (hi-IN) are the only Indian-language voices. Other languages fall back to the local service (Kannada) or to text.

## Manual voice checks (fill in by hand before the demo)

| Language | Date | Browser | Spoken phrase | Heard correctly? |
|---|---|---|---|---|
| Kannada | | | | |
| Hindi | | | | |
| English | | | | |

Machine translations can be wrong (for example NLLB rendered “Place bid” as “location bid” in Kannada before correction). A native speaker should review before any real deployment.