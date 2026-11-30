# Flow: live bidding → accept → transaction

**Files:** `backend/app/bidding.py`, `transactions.py`, `routes_core.py`, `frontend/src/app/listings/[id]/page.tsx`

## What happens
1. **Publish** (`publish_listing`): a listing moves `DRAFT → LIVE`, gets `ends_at`, and the farmer earns *listing* points (daily capped).
2. **Place/raise a bid** (`place_bid`) — one DB transaction:
   - `SELECT … FOR UPDATE` on the listing row serialises every bid, accept and close on that listing.
   - Rules: price ≥ the farmer's minimum; quantity ≤ lot; each **delivery term** (buyer pickup / farmer delivers) has its own ascending ladder, so a new bid must beat the top active bid of its term by the minimum increment (₹5/qtl); a buyer's raise supersedes their own previous bid as a new *revision* (price only rises, no withdrawal).
   - A partial unique index (`one_active_bid_per_buyer_listing_term`) makes "one active bid per buyer/term" a database guarantee, not just application logic.
   - A bid in the last 60 s resets the clock to 60 s (max 5 extensions) — server time only.
   - Outbid buyers and the farmer get notifications in the same transaction.
3. **Realtime**: events are queued on the DB session and published only **after commit** (SQLAlchemy `after_commit`), carrying a per-listing sequence number. Clients refetch on a gap or reconnect.
4. **Reject**: the bid leaves the ladder (`REJECTED`); that buyer may bid again.
5. **Accept** (`accept_bid`): locks the listing, checks the 24 h grace window, marks the bid `ACCEPTED`, the listing `SOLD`, creates the `Txn` (unique per listing and per bid → a double accept is impossible), rejects all other active bids, and creates **pending** sale points.
6. **Transaction**: `PENDING_PAYMENT → PAID → DISPATCHED → COMPLETED`, or `EXPIRED` (24 h unpaid, swept by an idempotent job), `CANCELLED`, `REFUNDED` (cancel after payment refunds the buyer's wallet and voids pending points).

## Why it is built this way
- Money and ordering decisions live in **one transaction per action** with row locks, so concurrent clients cannot create two winners.
- DB handlers are plain `def` endpoints (thread pool), so a request waiting on a row lock never blocks the server's event loop (a bug found by the E2E double-accept test).

## Tests
`backend/tests/test_flow.py` (ladders, double accept, 50 concurrent bids), `frontend/e2e/e1-trade.spec.ts` (E1), `scenarios.spec.ts` (E2).
