# Flow: registration, roles, verification and admin

**Files:** `backend/app/core.py` (JWT, role guards), `routes_core.py` (OTP, login, profile), `routes_admin.py`, `frontend/src/components/AuthFlows.tsx`, `Guard.tsx`

## Farmer registration (free, mobile + OTP)
1. The farmer picks a language first (22 + English), enters a mobile number, and requests an OTP.
2. The OTP provider is **simulated**: no SMS is sent. The code is hashed in the database (5-minute expiry, 5 attempts, rate limited) and, so the demo can proceed, returned to the screen inside a banner that says "Simulated OTP — no SMS is sent".
3. Verifying creates the farmer account if new (`registration_fee: 0`), stores the chosen language, and returns a JWT (7 days). Completing the profile (name, district, crops, acres) earns 50 points once (unique ledger key).

## Buyers and companies
Register with email + password (scrypt hash) and a buyer type (retailer, wholesaler, company, consumer). They are **unverified** until an admin verifies them; unverified buyers can browse and fund a wallet but cannot bid or chat (checked server-side by `require_verified_buyer`).

## Authorisation
Every route declares its role (`require("farmer")` …); handlers also check **object ownership** (a farmer can only touch their own listings/bids/transactions; a buyer only their own; others get 403/404). The UI `Guard` only avoids dead screens — the API is the real gate. Suspended users are rejected on every request. Tests: E10.

## Admin
Users (verify, suspend/unsuspend), listings (hide/unhide, cancel with reason), bids (void with reason; ladder updates live), transactions (cancel/refund), points rules (settings), overview charts, and an **audit log** of every action with actor, target and reason. Effects are visible to users immediately (E9).
