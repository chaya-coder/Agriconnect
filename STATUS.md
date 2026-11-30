# AgriConnect AI — STATUS

## Assumptions (blanks in the prompt)
- Deadline: Tue 1 Dec 2026 09:30 IST. Single builder (Claude + user), order A → B → C.
- No LLM / Sarvam / Bhashini / payment keys supplied: OTP, payments and LLM use labelled simulators/fallbacks. Real providers wired via env when keys exist.
- Docker not installed: PostgreSQL 16 portable binaries in `.tools/` (port 5433). docker-compose.yml provided for others.
- NO payment gateway of any kind (user decision): wallet top-up is an in-app sandbox simulator, labelled simulated, no external provider or keys.
- Everything must run free: no paid APIs; LLM optional (free tier), agent works without it.
- Qty stored in kg; prices per quintal (100 kg).

## Requirement matrix (state: NOT STARTED / IN PROGRESS / DONE / INCOMPLETE)
| ID | Item | State |
|---|---|---|
| M1 | Registration, OTP (simulated), profile, dashboard | NOT STARTED |
| M2 | Marketplace, listings, search, chat, buyer verification | NOT STARTED |
| M3 | Live bidding, order book, accept/reject, notifications | NOT STARTED |
| FD | FairDeal net-per-quintal ranking | NOT STARTED |
| M4 | KrishiSathi agent | NOT STARTED |
| M5 | 22-language voice | NOT STARTED |
| M6 | Rewards | NOT STARTED |
| M7 | Equipment marketplace + company UI | NOT STARTED |
| M8 | Market intelligence + forecast | NOT STARTED |
| M9 | Buyer wallet | NOT STARTED |
| ADM | Admin + audit log | NOT STARTED |
