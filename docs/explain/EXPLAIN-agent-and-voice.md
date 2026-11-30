# Flow: KrishiSathi agent, languages and voice

**Files:** `backend/app/agent.py`, `routes_agent.py`, `frontend/src/app/agent/page.tsx`, `frontend/src/lib/speech.ts`, `i18n.tsx`, `scripts/translate_nllb.py`

## Pipeline (works with no paid service and no LLM)
`speech → text (shown on screen) → intent + entities → typed backend tool → English template + numbers → translated template`
1. **Speech in**: the browser's Web Speech API (free). The transcript is shown; if the recogniser's confidence is low the agent asks "Did you say…?" instead of acting. Typing always works. Where the browser has no speech for a language, the screen says so.
2. **Intent**: multilingual keyword lexicons (crop names and intents in the major scripts, Indic digits normalised, units kg/quintal/ton converted). If the lexicon misses and a *local* Ollama model is configured (`OLLAMA_URL`, free, no key), it is used only to translate the message to English first; otherwise the agent says it did not understand.
3. **Tools** (object-level authorised, logged): prices, market recommendation, forecast, best bid (own listings only; calls the same FairDeal code), listing draft, points, offers, FAQ.
4. **Answer** = an English template + numbers returned by the tool. The UI translates the template with the same locale files as the UI and inserts the numbers verbatim, so numbers, units and crop names cannot be altered by translation.
5. **Speech out**: `speechSynthesis` if a voice exists for the language; otherwise the text is shown with a notice.

## Safety
- The agent **never publishes, bids, accepts, redeems or pays on its own**. A draft listing returns an HMAC-signed, 15-minute, user-bound action token; only `POST /agent/confirm` (a button on screen) executes it. Forged, expired or other-user tokens are rejected.
- Listing and chat text is untrusted data and is never executed as instructions; prompt-injection attempts change nothing (`test_agent.py`, 34 cases).

## Languages
All 22 scheduled languages + English are selectable. UI strings are English-keyed locale files; 19 languages are machine-translated with Meta's open NLLB-200 model running locally (labelled **unreviewed**), Kannada and Hindi core vocabulary is hand-corrected (also unreviewed by a native speaker). Bodo, Dogri and Konkani have no free model, so the UI says it falls back to English. See `LANGUAGES.md`.
