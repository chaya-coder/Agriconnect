# Flow: KrishiPool

**Files:** `backend/app/pools.py`, `routes_pool.py`, `models.py` (Pool, PoolMember, Listing.pool_id), `alembic/versions/0002_krishipool.py`, `frontend/src/app/pools/page.tsx`, `PoolStatement.tsx`, `backend/tests/test_pools.py` (13)

1. A farmer starts a pool (crop, own quantity, own grade, own minimum price). Nearby farmers (up to 75 km straight-line) with the same crop see it and **confirm by joining** (one membership per farmer; who is in a pool is hidden from outsiders).
2. The lead can **lock and list** when there are at least 2 farmers and at least 1,500 kg (one truckload). The pooled lot uses the **lowest declared grade** and the **highest member minimum price** (nobody sells below their own minimum).
3. Buyers bid once on the lot. On accept: gross is split by **quantity x grade factor** (A 1.00, B 0.95, C 0.90 - a labelled assumption); transport and handling are shared by quantity; largest-remainder rounding makes the shares add up to the paisa. Each member gets sale points on their own share (PENDING, then CONFIRMED on delivery, VOID on cancel or refund).
4. Integrity: pool and user rows are locked (`FOR UPDATE`) so simultaneous joins, listings or pool creations cannot duplicate anything - tested with threads.

**Honest limits:** no money moves between farmers inside the app (statements only; the buyer pays the sale as before); quality is farmer-declared; disputes need the platform admin.
