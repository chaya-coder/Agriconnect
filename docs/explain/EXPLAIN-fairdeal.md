# Flow: FairDeal (hero feature)

**Files:** `backend/app/fairdeal.py`, `routes_core.py::fairdeal`, `frontend/src/components/FairDeal.tsx`, `backend/tests/test_fairdeal.py`

**Idea:** the highest bid is not always the one that leaves the farmer the most money.

`estimated net = price × bid quantity − transport − handling − other costs`

- **Buyer pickup** → transport is 0. **Farmer delivers** → distance × rate per quintal-km × quantity. Distance is a **straight-line (haversine) estimate** between the farmer's and the buyer's OpenStreetMap-derived coordinates, clearly labelled — road distance is longer.
- Per bid it returns: gross, transport, handling, other, **total net, net per quintal, unsold quantity** (bids can be for part of the lot), price rank, **net rank**, and a `reversal` flag when the ranks differ. When the best-net bid is not the highest price, an `insight` sentence is produced.
- The farmer can edit the rate / handling / other costs as a **what-if**: the page re-calls the endpoint with query parameters; nothing is stored and no bid changes.
- It is always labelled **Estimate**, shows assumptions, source and time, and never claims guaranteed income.
- **The backend calculates; the agent only explains.** `agent.py::tool_best_bid` calls the same `rank()` function — the agent has no arithmetic of its own, so its numbers cannot disagree with the screen (tested in `test_agent.py::test_best_bid_matches_fairdeal_and_flags_reversal`).

**Example (seed):** Nashik ₹2,400/qtl, farmer delivers ~460 km → keeps far less than Bengaluru's ₹2,250/qtl buyer-pickup bid. FairDeal ranks Bengaluru first and highlights "Price rank #2 → Net rank #1".
