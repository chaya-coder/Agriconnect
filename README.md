# AgriConnect AI

**An intelligent farmer-to-market direct trading and bidding platform** — built for the CS&E JNNCE hackathon problem statement
*"AgriConnect AI – An Intelligent Farmer-to-Market Direct Trading and Bidding Platform"*.

Farmers list produce for free; verified buyers compete in a live, stock-market-style bidding room; the farmer sees what each bid
*really* leaves them (**FairDeal**), accepts one, and gets paid through the platform — guided by a multilingual voice-capable agent
(**KrishiSathi**) and market intelligence. **Everything runs free and offline: no paid APIs, no payment gateway, no API keys.**

## Hero feature: FairDeal
The highest price is not always the best deal. FairDeal estimates, per bid:
`net = price × quantity − transport − handling − other costs` and ranks bids by **net per quintal**, flagging *price reversals*
(a lower price that leaves the farmer more). Buyer pickup = zero transport; farmer delivery = straight-line distance (OpenStreetMap
coordinates) × an editable rate. Calculated and unit-tested in the backend (`backend/app/fairdeal.py`); the agent only explains the result.
It is always labelled an **estimate**, never guaranteed income.

## Features (by module)
| Module | What is built |
|---|---|
| M1 Registration/profile | Mobile + OTP (**simulated**, labelled), free, language at registration, profile, dashboard |
| M2 Marketplace | Listings with photos, quantity, farmer-declared quality, harvest date, expected + minimum price; search by crop/location/quantity/quality/price; per-listing farmer↔verified-buyer chat |
| M3 Live bidding | Per-delivery-term ascending price ladders, raise/outbid/reject, anti-sniping clock (60 s, max 5), live order book + chart over WebSockets with sequence numbers, notifications |
| M4 KrishiSathi agent | Typed backend tools (prices, markets, forecast, best bid, listing draft, points, offers, FAQ); confirmation required for any write |
| M5 Multilingual voice | 22 scheduled languages + English selectable; browser speech in/out where supported (see `LANGUAGES.md`) |
| M6 Rewards | Points for profile/listing/responding/accurate info/sales; pending → confirmed → void; redeem in store (1 pt = ₹1, 20 % cap); loyalty credits, **not cash** |
| M7 Equipment store | Seeds, fertilizers, tools, equipment; company offers; farmer-only discounts; compare up to 3; recommendations; checkout, tracking, history; company interface |
| M8 Market intelligence | Prices across markets, history vs current, demand proxy, market recommendation, Ridge forecast vs naive baseline with MAE/RMSE and uncertainty band |
| M9 Buyer wallet | Sandbox top-up with HMAC-signed callbacks (duplicates ignored), balance, history, receipts, refunds, low-balance alerts; optional until payment |
| Admin | Verify/suspend users, hide listings, void bids (with reason), cancel/refund transactions, audit log, points rules |

## Screenshots
All captured from a seeded demo database (`docs/screenshots/`, regenerate with `cd frontend && npx playwright test -c playwright.screens.config.ts`).

| | |
|---|---|
| ![Landing](docs/screenshots/01-landing.png) **Landing** | ![Farmer dashboard](docs/screenshots/03-farmer-dashboard.png) **Farmer dashboard with insight charts** |
| ![Live bidding and FairDeal](docs/screenshots/05-live-bidding-fairdeal.png) **Live bidding + FairDeal** | ![Order book and chart](docs/screenshots/05b-order-book-chart.png) **Order book + bid chart** |
| ![Buyer wallet](docs/screenshots/12-buyer-wallet.png) **Buyer wallet (sandbox)** | ![Market intelligence](docs/screenshots/09-market-intelligence.png) **Market intelligence + forecast vs baseline** |
| ![KrishiSathi agent](docs/screenshots/10-agent.png) **KrishiSathi agent** | ![Store](docs/screenshots/08-store.png) **Farm store with company offers** |
| ![Admin overview](docs/screenshots/14-admin-overview.png) **Admin overview** | ![Company](docs/screenshots/15-company.png) **Company interface** |
| ![Kannada](docs/screenshots/16-kannada-dashboard.png) **Kannada** | ![Urdu RTL](docs/screenshots/17-urdu-rtl-dashboard.png) **Urdu (right-to-left)** |
| ![Mobile dashboard](docs/screenshots/18-mobile-360-dashboard.png) **360 px mobile** | ![Mobile bidding](docs/screenshots/19-mobile-360-bidding.png) **360 px bidding** |

Also: `docs/TEST_REPORT.html` (test, forecast, language, accessibility and load charts) and `docs/DEMO_SCRIPT.md`.

## What is simulated or demo (honest list)
- **OTP**: simulated — no SMS is sent; the code is shown on screen and labelled.
- **Payments**: an in-app **sandbox** simulator signs and verifies callbacks like a gateway would. There is **no real payment gateway**.
- **Market data**: a **synthetic demo seed**, labelled "Demo seed" everywhere. A real Agmarknet/data.gov.in CSV can be loaded with `app/marketdata.py::load_csv`.
- **Translations**: machine-translated with AI4Bharat IndicTrans2 and marked *unreviewed* (English is the only reviewed locale).
- **Voice**: uses the browser's built-in speech APIs; coverage varies by browser/language — see `LANGUAGES.md`.
- **Quality grades** are farmer-declared and shown as such.

## Architecture
```
Next.js 16 (React, TS, Tailwind v4)  ──REST/WebSocket──▶  FastAPI modular monolith  ──▶  PostgreSQL
   i18n: English-string keys + locale JSON            bidding · transactions · wallet ledger · points ledger
   Web Speech API (free, in-browser)                   FairDeal · market/forecast (scikit-learn) · agent (typed tools)
```
- Bid, accept, pay, refund run in single DB transactions with `SELECT … FOR UPDATE`; partial unique indexes enforce one active bid
  per buyer/term and one accepted bid per listing; wallet and points are append-only ledgers with idempotency keys.
- WebSocket events carry sequence numbers; clients refetch on gaps/reconnect. Expiry sweeps are idempotent and restart-safe.
- Object-level authorisation on every route and every agent tool; agent turns are logged; listing/chat text is treated as untrusted data.

## Run locally (free, no Docker required)
Requirements: Python 3.11+, Node 20+, PostgreSQL 14+ (Docker optional).
```bash
# 1. database (any PostgreSQL; example uses port 5433)
createdb -p 5433 -U postgres agriconnect
# 2. backend
python -m venv .venv && . .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cp .env.example .env                                  # defaults work; edit DATABASE_URL if needed
cd backend && python seed.py                          # RICH demo data (drops & recreates tables); add --minimal for the small set the tests use
uvicorn app.main:app --port 8000
# 3. frontend (new terminal)
cd frontend && npm install && npm run dev             # http://localhost:3000
```
With Docker: `docker compose up --build` (see `docker-compose.yml`).

**Demo accounts** (all demo data; password for every non-farmer account `Demo@1234`):
farmers log in with a mobile number + simulated OTP (shown on screen): `9000000001` (Ravi, Kannada, the fully loaded demo farmer) and `9000000002`–`9000000006` ·
buyers `buyer1@…`, `buyer2@…`, `buyer3@…`, `buyer5@…`, `buyer6@…` (all `@agriconnect.demo`) · `buyer4@` (unverified, for the verification demo) · companies `agrotech@`, `kisan@`, `newco@` · admin `admin@agriconnect.demo`.
**Rich demo dataset** (`backend/demo_data.py`): 6 farmers, 7 buyers, 3 companies, 36 lots in every state, ~200 bids over 30 days, transactions in every status, wallet and points ledgers, store orders, chats, notifications, offers and an audit trail, so every screen, report and chart is populated (verified by an automated crawl: `frontend/e2e/demo-data.spec.ts`). Brand-new accounts start empty on purpose and show friendly first-use guidance.
**One-command reset**: start the API with `ALLOW_DEV_RESET=1`, then `curl -X POST "localhost:8000/api/dev/reset?mode=demo"` (rich data) or without `mode` (minimal); or stop the API and run `python backend/seed.py`.

## Tests
```bash
cd backend && pytest tests            # FairDeal, ladders, accept/reject, wallet/refund, callbacks, concurrency, agent, analytics, demo-data consistency (71 tests)
cd frontend && npx playwright test    # end-to-end on real frontend + backend + PostgreSQL (needs API with ALLOW_DEV_RESET=1)
```
Concurrency tests run on real PostgreSQL (50 simultaneous bids, double accept, duplicate payment callback).

## Optional local services (free, no API keys)
- **Kannada speech output**: `tts/service.py` runs Meta's open MMS-TTS model on CPU (`uvicorn service:app --port 8001` in an environment with torch + transformers). The backend proxies `/api/tts`; if it is not running the app says speech output is unavailable. Hindi and English use browser voices.
- **Local LLM** (optional): set `OLLAMA_URL` to a local Ollama server to help the agent translate unrecognised phrases. The agent works without it.
- **Translations**: `scripts/translate_nllb.py` machine-translates the UI with Meta's NLLB-200 model; `scripts/apply_overrides.py` applies hand-corrected strings; `scripts/extract_strings.py` rebuilds the string list.
- **Reports**: dashboards and `/reports` show charts computed from live data (print / save as PDF, CSV export). `python scripts/make_report.py` builds `docs/TEST_REPORT.html` (evidence charts) from real test runs.

## Documentation
`docs/API.md` + `docs/openapi.json` (API) · `docs/explain/` (one page per core flow) · `docs/DEMO_SCRIPT.md` · `docs/QA.md` (judge questions) · `LANGUAGES.md` · `STATUS.md` (requirement matrix and test evidence) · `docs/TEST_REPORT.html` (charts).
Interactive API docs: **http://localhost:8000/docs**. Environment variables: `.env.example`. Database migrations: `cd backend && alembic upgrade head`.

## Attribution
- Frameworks: Next.js, React, Tailwind CSS, Chart.js, lucide-react, FastAPI, SQLAlchemy, scikit-learn, pandas, NumPy, Playwright, PostgreSQL.
- Fonts: Fraunces and Figtree (Google Fonts, OFL).
- Translation: AI4Bharat **IndicTrans2** (`ai4bharat/indictrans2-en-indic-dist-200M`, MIT) run locally.
- Market data: synthetic demo seed generated by this project. Agmarknet / data.gov.in are the intended real sources (not bundled).
- Maps/coordinates: OpenStreetMap city-centre coordinates (© OpenStreetMap contributors, ODbL) for straight-line distance estimates.
- Problem statement: CS&E, JNN College of Engineering, Shivamogga.
