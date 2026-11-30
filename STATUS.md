# AgriConnect AI — STATUS

_Last updated: 30 Nov 2026. States: **DONE** (built + verified by a test that ran and passed), **PARTIAL** (works, with a stated limit), **NOT DONE**._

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
| M5 | 22-language voice | language menu, `/agent` | — | — | E7, E6 (recogniser stubbed) | 8 | **PARTIAL** — see `LANGUAGES.md` |
| M6 | Rewards | `/rewards`, store | `/rewards`, `/store/orders` | points_entries | test_flow, E1, E5 | 6, 7 | DONE |
| M7 | Equipment marketplace + company interface | `/store`, `/store/orders`, `/company` | `/store/*`, `/company/*` | products, offers, orders | E5 | 8 | DONE |
| M8 | Market intelligence + forecast | `/market` | `/market/*` | market_prices | E8, forecast metrics in UI | 8 | DONE (data is a labelled demo seed) |
| M9 | Buyer wallet | `/wallet`, `/transactions/[id]` | `/wallet/*`, `/transactions/*` | wallet_entries, payment_intents | test_flow, E1, E3 | 3, 7 | DONE (sandbox) |
| ADM | Admin + audit log | `/admin` | `/admin/*` | audit_log, settings | E9 | 8 | DONE |
| RPT | Reports with charts | dashboards, `/reports` (print/CSV) | `/analytics/*` | — | test_analytics (3), E9 | 8 | DONE |

Optional items (QR produce passport, image processing, multi-agent): **not built** (planned only after everything above passes). Blockchain: not planned.

## Test evidence (real numbers; see `docs/TEST_REPORT.html` when generated)
| Suite | Result |
|---|---|
| Backend pytest (FairDeal, ladders, accept/reject, wallet, refunds, callbacks, concurrency, agent, analytics) | **53 passed**, 0 failed |
| E2E E1 full trade — desktop and 360 px | passed (2/2) |
| E2 ladder rules, E3 wallet, E4 profile/search/chat, E9 admin, E10 access/recovery | passed (5/5) |
| E5 company → store → redeem → track, E8 market dashboard | passed (2/2) |
| E6 agent text + voice wiring (recogniser stubbed) | passed (2/2) |
| E7 22 languages | pending final translation run |
| Accessibility (axe-core WCAG 2 A/AA, all screens, desktop + 360 px) + keyboard | pending re-run after fixes |
| Load test (k6 not installed → free npm tool), restart-during-auction, secret/dependency scans | pending |

## Bugs found by tests and fixed (honest log)
1. WebSocket handler kept a DB transaction open per connection (blocked maintenance, would exhaust the pool).
2. `async def` endpoints using a blocking DB session froze the event loop on row-lock waits (double-accept deadlocked on the real server; hidden by TestClient). Fixed: sync handlers + `after_commit` event publishing.
3. Agent crop lexicon matched "rice" inside "price"; Marathi inflected crop names missed.
4. Contrast of caption text below WCAG AA; chart canvases lacked text alternatives; scrollable tables not keyboard-reachable; label-in-name on the language button.

## Known limits (say these out loud in the demo)
- OTP, payments and the market data are simulated/synthetic and labelled so.
- Machine-translated UI is unreviewed; Bodo, Dogri and Konkani have no free model (English fallback shown).
- Browser speech coverage varies; recorded-audio recognition cannot be automated here and needs a manual check.
- Straight-line distance, not road distance, drives FairDeal transport.
