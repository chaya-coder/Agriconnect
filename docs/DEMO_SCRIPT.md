# Demo script (about 8 minutes) — AgriConnect AI

**Before you start (one command):** start the API with `ALLOW_DEV_RESET=1`, then `curl -X POST "localhost:8000/api/dev/reset?mode=demo"` — this loads the rich demo dataset, so every screen already has data. For step 1 use a brand-new mobile number (it starts empty on purpose); for everything else use the seeded farmer 9000000001 (OTP shown on screen). Open four browser profiles/windows: **Farmer**, **Buyer 1**, **Buyer 2/3** (can share one window by logging in/out), **Admin**.
Accounts: farmer = a brand-new number (e.g. 9876500123); buyers `buyer1/2/3@agriconnect.demo`; admin `admin@agriconnect.demo`; password `Demo@1234`.
Backup: `docs/evidence/` screenshots + the recorded video; local run needs no internet except Chrome's own speech recogniser.

| # | Say | Do | Proof point |
|---|---|---|---|
| 1 | "A farmer registers free — no fee, no subscription." | `/register` → tap **ಕನ್ನಡ** → mobile number → note the **Simulated OTP** banner → enter code | Free, language chosen at sign-up, OTP honestly labelled simulated |
| 2 | "She completes her profile and earns 50 points." | Profile → district, crop Tomato, acres → Save | Points appear on the dashboard |
| 3 | "She lists tomatoes — by voice if the room allows, otherwise typed." | `/listings/new` (or KrishiSathi: "I want to sell 500 kg tomato", then prices → **Confirm & publish**) | Agent never publishes without the on-screen confirm |
| 4 | "A buyer shows the prepaid wallet." | Buyer 1 → Wallet → **Add funds** → sandbox pay → receipt → history | Sandbox, signed callback, optional until payment |
| 5 | "Three buyers compete live." | Buyers bid pickup/deliver; farmer's screen updates **without reload**; raise a bid | Live order book, chart, ladders per delivery term |
| 6 | "**The highest price is not always the best deal.**" | Farmer's FairDeal panel → point at **Price rank #2 → Net rank #1** and "You keep per quintal" | Transport vs pickup, estimate label, what-if sliders |
| 7 | "She rejects one, accepts the best for her." | **Reject** one → **Accept this bid** → confirm | Listing closes; transaction + **pending** points |
| 8 | "The buyer pays from the wallet; delivery is confirmed." | Buyer → Pay from wallet → receipt; farmer **Mark dispatched**; buyer **confirm delivery** | Points move pending → confirmed; ledger reconciles |
| 8b | "Should she accept now or wait?" | Farmer lot with bids -> **WaitWise** card: move the urgency slider, read the table, point at the rain/assumption labels | Honest estimate, ACCEPT / SPLIT / WAIT with the reason |
| 8c | "Can she trust these bids?" | Farmer: **Check this bid** badge on Swift Trade Hub (farmer 9000000004's lot) -> Admin **TrustShield** tab: risk 97, plain reasons, Keep watching -> Audit log | Four algorithms, UCI-validated, flag not accusation |
| 8d | "Small lot? Pool with neighbours." | Farmer 9000000001 -> **Pool with neighbours** -> join the Rice pool -> farmer 9000000002 **Lock and list** -> one 1,700 kg lot | Truckload power, fair split, shares to the paisa |
| 9 | "Then the extras" (as time allows) | Store: compare 3 products, redeem points, order, track · KrishiSathi in Kannada (Listen button) · Market **PriceNet** forecast range vs baseline (honest label) · language switch (RTL: Urdu) · Admin overview charts, void a bid, audit log · Reports → Print | Rewards, equipment, agent, 22 languages, forecast honesty, admin |

## If something breaks
- No internet for Chrome speech: type instead (the app says so). - API down: show the recorded video. - A page errors: reload; state is in PostgreSQL.
- Never claim: real SMS, real payments, real Agmarknet prices, native-reviewed translations. Say "simulated / demo / unreviewed" — they are labelled on screen.
