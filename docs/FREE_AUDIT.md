# Free-only audit

Rule: everything runs free; no payment gateway; no API keys. Enforced by `backend/tests/test_free_only.py` (fails on any payment/paid-API dependency or URL).

| Component | Cost | Notes |
|---|---|---|
| FastAPI, SQLAlchemy, PostgreSQL, scikit-learn, pandas | Free OSS | local |
| Next.js, React, Tailwind, Chart.js | Free OSS | local |
| Wallet top-up | Free | in-app labelled sandbox, HMAC-signed callbacks, no gateway |
| OTP | Free | simulated, labelled; swap `deliver_otp()` for SMS in production |
| NLLB-200 translation, MMS-TTS Kannada | Free (research licences) | local, no key |
| Ollama LLM | Free, optional | agent works without it |
| Web Speech API | Free | browser/Google recogniser; typing always works |
| Open-Meteo weather | Free, no key | CC BY 4.0, attribution, non-commercial |
| Chronos-Bolt Tiny | Free (Apache-2.0) | local CPU |
| UCI Shill Bidding data | Free (CC BY 4.0) | public download |
| CEDA Agmarknet prices | Free open data | cite source |
| OpenStreetMap data | Free (ODbL) | attribution |
