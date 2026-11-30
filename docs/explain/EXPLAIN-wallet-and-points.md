# Flow: wallet, payments and reward points

**Files:** `backend/app/core.py` (ledgers), `routes_wallet.py`, `transactions.py`, `routes_store.py`

## Buyer wallet (no real payment gateway — free build)
- The wallet is an **append-only ledger** (`wallet_entries`): balance = sum of entries; each entry has a unique **idempotency key** and a stored `balance_after`. Money columns are `NUMERIC(14,2)`.
- `wallet_post` locks the user row, ignores a repeated idempotency key, and refuses to go negative (HTTP 402).
- **Top-up** uses an in-app **sandbox simulator** (labelled): `/wallet/topup` creates an intent; the simulator signs `intent|status|amount` with HMAC-SHA256 and posts it to our own verifier `/wallet/callback`, which checks the signature server-side, checks the amount, and ignores duplicates (`topup:<id>` key). A forged or repeated callback changes nothing.
- **Pay** an accepted bid: debits the wallet with key `pay:<txn>` (retries are harmless), creates a receipt number, notifies both sides. **Refund**: cancel after payment and before dispatch credits the wallet with `refund:<txn>`. Low balance (< ₹500) and payment success trigger notifications.
- Funding is optional: bidding needs no balance — only paying does.

## Reward points (loyalty credits, not cash or a loan)
- Also an append-only ledger (`points_entries`) with `UNIQUE(user, kind, ref)` so a reward can only be granted once. Rules are admin-configurable (`settings`): profile 50; listing 10 (daily cap 50); responding to a bid 2 (daily cap 10); buyer confirms "as described" 20; sale 1 per ₹100.
- **Sale points are `PENDING` at acceptance, `CONFIRMED` at completion, `VOID` on cancel/refund/expiry.**
- **Redeem** in the store: 1 point = ₹1, capped at 20 % of the order, never below zero; redemption is a negative ledger entry, and cancelling the order returns the points.

## Tests
`test_flow.py::test_full_trade_points_and_wallet`, `::test_cancel_after_payment_refunds_and_voids_points`, `::test_duplicate_and_forged_callbacks`; E2E E3 (wallet reconciliation: sum of ledger = balance) and E5 (points redemption).
