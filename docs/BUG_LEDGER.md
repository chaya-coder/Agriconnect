# Bug ledger — every defect found by testing, and what happened to it

Counts are from this file; each row names the test that now guards it. "Found by" says which activity exposed it.

## A. Functional, concurrency and platform bugs (found during build and test)

| # | Area | Defect | Found by | Status |
|---|---|---|---|---|
| 1 | Realtime | WebSocket events never reached browsers (transaction ended before events were published) | E2E live-update test | Fixed (after_commit publishing) |
| 2 | Realtime | Async event loop deadlocked when a sync handler published inside the request | Stress test | Fixed (queue + flush) |
| 3 | Agent | Lexicon missed common crop/intent words ("rate", Kannada/Hindi synonyms) | Agent tests | Fixed |
| 4 | UI | 360 px horizontal overflow on several pages | Responsive E2E | Fixed |
| 5 | UI | Accessibility: charts without data tables, unlabelled controls, low contrast | axe + E2E | Fixed |
| 6 | Load | Request storm exhausted the DB pool | Load test | Fixed (pool sizing, release before slow work) |
| 7 | UI | Empty states shown on pages that should have data | Data crawl E2E | Fixed (richer demo data, honest empty states elsewhere) |
| 8 | Auth | OTP resend/lock edge cases | OTP E2E | Fixed |
| 9 | Analytics | Charts showed 0 after midnight IST (UTC vs local day mismatch) | Manual check | Fixed (IST bucketing) |
| 10 | Core | `award()` relied on `rowcount`, which is -1 for ON CONFLICT inserts (points could be skipped) | Security test | Fixed (RETURNING) |
| 11 | PriceNet | Forecast cache mutated shared objects; DB connection held during training | Review | Fixed |
| 12 | KrishiPool | Two simultaneous pool creations could both succeed | Concurrency test | Fixed (row locks) |
| 13 | PriceNet | Ensemble worse than naive on first evaluation | Real-data evaluation | Fixed (persistence member, shrinkage); result reported honestly |
| 14 | TrustShield | Simple average diluted detectors | Evaluation | Fixed (logistic stacking) |
| 15 | UI | WaitWise intro text below WCAG contrast on the listing page | axe (second pass) | Fixed |
| 16 | UI | Scrollable tables not keyboard-focusable (WaitWise, TrustShield, KrishiPool statements) | axe (second pass) | Fixed |

## B. Security findings (independent red-team) — 16, all fixed
See `SECURITY_AUDIT.md`. Critical 1, High 3, Medium 9, Low 2, Info 1.

## C. Test-suite defects (the product was right, the test was stale) — 6, all fixed
| # | Test | Cause | Fix |
|---|---|---|---|
| C1 | Wallet callback E2E | Signed with the removed published default secret | Reads the machine secret |
| C2 | Skip-link keyboard test | Phone field auto-focuses, so Tab no longer starts at the skip link | Focuses the skip link directly and checks it becomes visible |
| C3 | Profile switcher E2E | Signing in applies the farmer's saved language (Kannada), English selectors missed | Forces English after sign-in |
| C4 | Language fallback banner | Banner is now correctly translated into the fallback language | Matches the status banner, not English words |
| C5 | Market dashboard E2E | New PriceNet tables repeat "Naive baseline" / "MAE" | Strict selectors narrowed |
| C6 | Whole suite from one address | New per-device OTP/login limits were hit by hundreds of scripted sign-ins | `DEMO_RELAX_LIMITS=1` set only by the scripted demo start; production keeps strict limits |

## Totals
- Product bugs found and fixed: **16 functional + 16 security = 32**, open: **0**.
- Test-suite defects fixed: **6**.
- Residual risks (not bugs, stated in `SECURITY_AUDIT.md`): JWT in localStorage, per-process rate limiter, WebSocket token in query string, collusion needs KYC.
