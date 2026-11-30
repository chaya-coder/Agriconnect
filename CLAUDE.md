# AgriConnect AI — project rules for Claude

## Repository rule (set by the user, applies to every session in this project)
- **All code for this project is pushed to https://github.com/chaya-coder/Agriconnect (branch `main`).** Do not use any other remote or host.
- Commit small verified slices and push throughout (never invent authorship, never backdate).
- Never commit secrets: `.env`, keys, tokens. `.env.example` only. `.tools/`, `.venv/`, `node_modules/`, `uploads/` are git-ignored.

## Working rules
- Everything must run **free**: no paid APIs, **no payment gateway of any kind** (wallet top-up is an in-app labelled sandbox), OTP is simulated and labelled, LLM is optional and local (Ollama) — the agent must work without it.
- Subagents one at a time, never in parallel (see user's global CLAUDE.md).
- Label data honestly: Live / Historical / Forecast / Demo seed / AI explanation; machine translations are "unreviewed".
- Money is NUMERIC; wallet and points are append-only ledgers; trade actions go through the backend DB with row locks.
- Done means the check ran and passed; never weaken a test.

## Layout
- `backend/` FastAPI + SQLAlchemy + PostgreSQL (portable PG in `.tools/pgsql`, port 5433). Tests: `cd backend && ../.venv/Scripts/python -m pytest tests`.
- `frontend/` Next.js 16 (client-driven), Tailwind v4. i18n keys are English strings; locale files in `frontend/src/locales/`.
- `scripts/` string extraction + IndicTrans2 translation (translation venv in `.tools/translate`).
- Stop the API server before `python seed.py` (it drops tables); use `POST /api/dev/reset` (needs `ALLOW_DEV_RESET=1`) for in-place reset.
- Status: see `STATUS.md`. Language coverage: `LANGUAGES.md` (to be written).
