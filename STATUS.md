# AgriConnect AI — STATUS

_Last updated: 1 Dec 2026. Latest runs: backend 167 passed; browser E2E 66 passed (0 failed, 0 flaky); load test 0 server errors; 32 product bugs found and fixed (see docs/BUG_LEDGER.md), 0 open; 16 red-team findings fixed (docs/SECURITY_AUDIT.md). States: **DONE** (built + verified by a test that ran and passed), **PARTIAL** (works, with a stated limit), **NOT DONE**._

## Assumptions (blanks in the build prompt)
- Deadline Tue 1 Dec 2026 09:30 IST; one builder (Claude) with the user as product owner.
- **Everything runs free**: no paid APIs. **No payment gateway of any kind** (user decision) — wallet top-up is an in-app labelled sandbox. OTP is simulated and labelled. LLM is optional and local (Ollama); the agent works without it.
- Docker is not installed on the build machine: PostgreSQL 16 portable binaries in `.tools/` (port 5433). `docker-compose.yml` is provided for others (not run here).
- Quantities in kg; prices per quintal (100 kg).
- Market data is a **labelled synthetic seed** (real Agmarknet/data.gov.in needs a free API key that was not available). A loader for a real CSV is included.

## Requirement matrix
| ID | Requirement | Screen | API | Tables | Tests | Demo step | State |
|---|---|---|---|---|---|---|---|
| M1 | Farmer registration (mobile+OTP simulated, free, language, profile, dashboard) | `/register` `/login` `/profile` `/dashboard` | `/auth/otp/*`, `/me` | users, otps | E1, E4, test_flow | 1 | DONE |
| M2 | Marketplace: listings (photos, qty, quality, harvest, prices, location), buyer registration + admin verification, search, chat | `/listings` `/listings/new` `/listings/[id]` | `/listings`, `/uploads`, `/listings/{id}/chat`, `/auth/buyer/register` | listings, chat_messages | E1, E4, E9 | 2 | DONE |
| M3 | Live bidding: ladders, raise, reject/accept, history, chart, notifications | `/listings/[id]` | `/listings/{id}/bids`, `/bids/{id}/accept|reject`, `/ws` | bids, transactions, notifications | E1, E2, concurrency tests | 4, 6 | DONE |
| FD | FairDeal net-per-quintal ranking | FairDeal panel | `/listings/{id}/fairdeal` | — | test_fairdeal (6), E1, agent test | 5 | DONE |
| M4 | KrishiSathi agent (text + voice) | `/agent` | `/agent/chat`, `/agent/confirm` | audit_log | test_agent (34), E6 | 8 | DONE (LLM optional; templated by design) |
| M5 | 22-language voice | language menu, `/agent`, Listen button | `/tts` | — | E7 (23 languages), E6 (recogniser stubbed) | 8 | **PARTIAL** — all 22 selectable; 19 machine-translated (Santali may be partial); Bodo, Dogri, Konkani have no free model; Kannada speech output local, English/Hindi via browser; recorded-audio recognition untested. See `LANGUAGES.md` |
| M6 | Rewards | `/rewards`, store | `/rewards`, `/store/orders` | points_entries | test_flow, E1, E5 | 6, 7 | DONE |
| M7 | Equipment marketplace + company interface | `/store`, `/store/orders`, `/company` | `/store/*`, `/company/*` | products, offers, orders | E5 | 8 | DONE |
| M8 | Market intelligence + forecast | `/market` | `/market/*` | market_prices | E8, forecast metrics in UI | 8 | DONE (data is a labelled demo seed) |
| M9 | Buyer wallet | `/wallet`, `/transactions/[id]` | `/wallet/*`, `/transactions/*` | wallet_entries, payment_intents | test_flow, E1, E3 | 3, 7 | DONE (sandbox) |
| ADM | Admin + audit log | `/admin` | `/admin/*` | audit_log, settings | E9 | 8 | DONE |
| DATA | Rich demo dataset (`backend/demo_data.py`, `python seed.py`; `--minimal` for tests) | all screens | `/dev/reset?mode=demo` | all | test_demo_data (8), demo-data.spec (17) | all | DONE |
| RPT | Reports with charts | dashboards, `/reports` (print/CSV), `docs/TEST_REPORT.html` | `/analytics/*` | — | test_analytics (3), E9, E8 | 8 | DONE |

Optional items (QR produce passport, image processing, multi-agent): **not built** (planned only after everything above passes). Blockchain: not planned.

## Test evidence (real numbers from runs on 30 Nov 2026; charts in `docs/TEST_REPORT.html`, raw files in `docs/evidence/`)
| Suite | Passed | Failed | Blocked / not executed |
|---|---|---|---|
| Backend pytest (FairDeal, ladders, accept/reject, wallet, refunds, signed callbacks, 50-bid race, double accept, agent 34 cases, analytics, TTS proxy, demo-data ledger consistency) | **71** | 0 | 0 |
| End-to-end Playwright on real frontend + backend + PostgreSQL (E1 desktop + 360 px, E2, E3, E4, E5, E6 x2, E8, E9, E10, E7 across 23 languages, accessibility x2 viewports, keyboard, **17 empty-state crawls** over every seeded persona and page) | **55** | 0 | 0 |
| E1 full trade, three consecutive runs per viewport | **6 / 6** | 0 | — |
| Accessibility: axe-core WCAG 2 A/AA on 36 page scans (all roles, desktop + 360 px) | 36 scans, **0 findings of any severity** | 0 | manual screen-reader pass **not executed** |
| Load run (autocannon + 400-bid storm, 20 concurrent) | 0 server errors; storm: 118 accepted, 282 ladder rejections; integrity checks held | 0 | k6 not used (not installed) |
| Rich demo dataset: no seeded persona (6 farmers, 5 buyers, admin, 3 companies) sees an empty state or empty chart on any page (`demo-data.spec.ts`) | **17 / 17** | 0 | brand-new accounts start empty by design |
| Clean-clone audit of the published repo (`scripts/audit_clean_clone.sh`: checklist files, pip install, 54 backend tests, npm ci, tsc, next build, seed) | **all checks passed** (`docs/evidence/clean-clone-audit.txt`) | 0 | — |
| Secret scan (files + git history), `npm audit`, `pip-audit` | clean / 0 vulnerabilities / none | 0 | — |
| Voice: recorded audio recognition per language | — | — | **Not executed** (needs a human with a microphone; see `LANGUAGES.md`) |
| Restart during a live auction | — | — | **Not executed** as a dedicated test (state lives in PostgreSQL; expiry sweeps are idempotent) |

E2E runs use deterministic test adapters only for: OTP (simulated provider, code read from the API), payments (in-app sandbox), speech recogniser (stubbed in the voice-wiring test). Real LLM/speech providers were not involved.

## Bugs found by tests and fixed (honest log)
1. WebSocket handler kept a DB transaction open per connection (blocked maintenance, would exhaust the pool).
2. `async def` endpoints using a blocking DB session froze the event loop on row-lock waits (double-accept deadlocked on the real server; hidden by TestClient). Fixed: sync handlers + `after_commit` event publishing.
3. Agent crop lexicon matched "rice" inside "price"; Marathi inflected crop names missed.
4. Contrast of caption text below WCAG AA; chart canvases lacked text alternatives; scrollable tables not keyboard-reachable; label-in-name on the language button and notification badge.
5. At 360 px the header and hidden chart data tables overflowed in translated languages (found by E7); fixed with a compact header and wrapped hidden tables.
6. The first load-test bid storm placed no bids (every request rejected) and proved nothing; replaced by a controlled storm with integrity checks.

## Known limits (say these out loud in the demo)
- OTP, payments and the market data are simulated/synthetic and labelled so.
- Machine-translated UI is unreviewed; Bodo, Dogri and Konkani have no free model (English fallback shown).
- Browser speech coverage varies; recorded-audio recognition cannot be automated here and needs a manual check.
- Straight-line distance, not road distance, drives FairDeal transport.
