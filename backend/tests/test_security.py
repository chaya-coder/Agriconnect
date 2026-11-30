"""Regression tests for every finding of the independent red-team audit (see docs/SECURITY_AUDIT.md)."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import jwt as pyjwt
import pytest
from sqlalchemy import func, select

from app import config, core
from app.db import SessionLocal
from app.models import AuditLog, Listing, PointsEntry, Setting
from conftest import H, fund, make_listing, mk_user


# ---------------- F1: secrets are never the published defaults ----------------
def test_no_published_default_secrets_and_purpose_keys_differ():
    assert config.JWT_SECRET not in ("dev-only-change-me", "change-me") and len(config.JWT_SECRET) >= 32
    assert config.PAYMENT_SECRET != "dev-sandbox-webhook-secret" and len(config.PAYMENT_SECRET) >= 32
    assert config.derive("otp") != config.derive("agent") != config.JWT_SECRET


def test_forged_admin_token_with_the_old_default_secret_is_rejected(client, admin):
    forged = pyjwt.encode({"sub": str(admin[0]), "role": "admin", "exp": int(time.time()) + 3600}, "dev-only-change-me", algorithm="HS256")
    assert client.get("/api/admin/stats", headers=H(forged)).status_code == 401
    alg_none = pyjwt.encode({"sub": str(admin[0]), "role": "admin"}, None, algorithm="none")
    assert client.get("/api/admin/stats", headers=H(alg_none)).status_code == 401


def test_forged_payment_callback_with_the_old_default_secret_is_rejected(client, buyers):
    b, tk = buyers[0]
    iid = client.post("/api/wallet/topup", json={"amount": 500}, headers=H(tk)).json()["intent_id"]
    import hashlib, hmac
    sig = hmac.new(b"dev-sandbox-webhook-secret", f"{iid}|SUCCEEDED|500.00".encode(), hashlib.sha256).hexdigest()
    assert client.post("/api/wallet/callback", json={"intent_id": iid, "status": "SUCCEEDED", "amount": "500.00", "signature": sig}).status_code == 400


def test_token_with_bad_subject_is_401_not_500(client):
    for sub in ("abc", "", "99999999999999999999", None):
        t = pyjwt.encode({"sub": sub, "exp": int(time.time()) + 600}, config.JWT_SECRET, algorithm="HS256") if sub is not None else pyjwt.encode({"exp": int(time.time()) + 600}, config.JWT_SECRET, algorithm="HS256")
        assert client.get("/api/me", headers=H(t)).status_code == 401


# ---------------- F2: OTP code is shown only when the environment opts in ----------------
def test_otp_code_is_not_returned_unless_demo_flag_is_set(client, monkeypatch):
    monkeypatch.delenv("OTP_SHOW_CODE", raising=False)
    r = client.post("/api/auth/otp/request", json={"phone": "9812345670"}).json()
    assert r["sent"] and "demo_code" not in r
    monkeypatch.setenv("OTP_SHOW_CODE", "0")
    assert "demo_code" not in client.post("/api/auth/otp/request", json={"phone": "9812345671"}).json()


def test_concurrent_otp_requests_issue_exactly_one_code(client):
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda _: client.post("/api/auth/otp/request", json={"phone": "9812345672"}).status_code, range(8)))
    assert res.count(200) == 1                                   # cooldown cannot be raced
    with SessionLocal() as db:
        from app.models import Otp
        assert db.scalar(select(func.count()).select_from(Otp).where(Otp.phone == "9812345672", Otp.used.is_(False))) == 1


def test_demo_number_range_cannot_be_self_registered_outside_demo_mode(client, monkeypatch):
    monkeypatch.delenv("ALLOW_DEV_RESET", raising=False)
    code = client.post("/api/auth/otp/request", json={"phone": "9000000077"}).json()["demo_code"]
    r = client.post("/api/auth/otp/verify", json={"phone": "9000000077", "code": code})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "reserved"


# ---------------- F3: dev routes ----------------
def test_dev_reset_and_login_as_need_flag_and_header(client, monkeypatch):
    monkeypatch.delenv("ALLOW_DEV_RESET", raising=False)
    assert client.post("/api/dev/login-as", json={"user_id": 1}, headers={"X-AgriConnect-Dev": "1"}).status_code == 404
    monkeypatch.setenv("ALLOW_DEV_RESET", "1")
    assert client.post("/api/dev/login-as", json={"user_id": 1}).status_code == 403
    assert client.post("/api/dev/reset").status_code in (403, 404)            # the reset route only exists in demo mode and also needs the header


def test_self_registered_buyer_cannot_become_a_demo_account(client):
    r = client.post("/api/auth/buyer/register", json={"name": "Evil", "email": "evil@agriconnect.demo", "password": "StrongPass1", "buyer_type": "retailer"})
    assert r.status_code == 422


# ---------------- F5 / F6: abuse of bids, points and the sandbox ----------------
def test_bid_dust_and_absurd_prices_are_rejected(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    b, tk = buyers[0]
    post = lambda price, qty: client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": price, "quantity_kg": qty}, headers=H(tk))
    assert post(2000, 0.01).status_code == 422
    assert post(2000, 9).status_code == 422                                      # below the 10 kg dust floor
    assert post(999_999_999_999, 500).status_code == 422
    assert post(30_000, 500).status_code == 422                                  # >10x the expected price
    assert post("1e30", 500).status_code == 422 and post("NaN", 500).status_code == 422 and post("Infinity", 500).status_code == 422
    assert post(2000, 500).status_code == 200


def test_wash_trading_cannot_farm_unlimited_points(client, farmer, buyers):
    f, ft = farmer
    b, tk = buyers[0]
    fund(client, tk, 100000)
    got = []
    for _ in range(4):                                       # the same buyer repeatedly buys from the same farmer at a high price
        li = make_listing(client, ft, expected_price=90000, min_price=1800)
        bid = client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 80000, "quantity_kg": 1000}, headers=H(tk)).json()
        tid = client.post(f"/api/bids/{bid['id']}/accept", headers=H(ft)).json()["transaction_id"]
        with SessionLocal() as db:
            got.append(sum(r.points for r in db.execute(select(PointsEntry).where(PointsEntry.ref == f"txn:{tid}", PointsEntry.kind == "sale")).scalars()))
    assert got == [500, 500, 0, 0]                           # 1000 per buyer-farmer pair per day, then nothing
    assert max(got) <= config.SALE_POINTS_TXN_CAP and sum(got[:3]) <= config.SALE_POINTS_PAIR_DAILY_CAP        # per sale and per pair per day


def test_sandbox_topup_has_a_daily_limit(client, buyers):
    b, tk = buyers[0]
    codes = [client.post("/api/wallet/topup", json={"amount": 100000}, headers=H(tk)).status_code for _ in range(3)]
    assert codes == [200, 200, 422]
    assert client.post("/api/wallet/topup", json={"amount": 100001}, headers=H(buyers[1][1])).status_code == 422       # per-top-up cap
    assert client.post("/api/wallet/topup", json={"amount": -5}, headers=H(buyers[1][1])).status_code == 422


def test_sandbox_pay_endpoint_disappears_when_a_real_gateway_is_enabled(client, buyers, monkeypatch):
    b, tk = buyers[0]
    iid = client.post("/api/wallet/topup", json={"amount": 500}, headers=H(tk)).json()["intent_id"]
    monkeypatch.setenv("SANDBOX_PAYMENTS", "0")
    assert client.post(f"/api/wallet/sandbox/pay/{iid}", headers=H(tk)).status_code == 404


# ---------------- F7: pools ----------------
def test_pool_quantity_cap_and_location_lock(client):
    a = mk_user("farmer", name="A", phone="9000000031", lat=13.93, lon=75.57, state="K", district="S")
    b = mk_user("farmer", name="B", phone="9000000032", lat=11.0, lon=76.9, state="T", district="C")
    pid = client.post("/api/pools", json={"crop": "Tomato", "quantity_kg": 800, "quality": "A", "min_price": 1800}, headers=H(a[1])).json()["id"]
    assert client.post("/api/pools", json={"crop": "Rice", "quantity_kg": 1_000_000, "quality": "A", "min_price": 1800}, headers=H(a[1])).status_code == 422
    assert client.patch("/api/me", json={"lat": 14.0}, headers=H(a[1])).status_code == 409                 # cannot move the farm while pooled
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 100, "quality": "B", "min_price": 1700}, headers=H(b[1])).status_code == 422   # out of range
    assert client.patch("/api/me", json={"lat": 14.0}, headers=H(b[1])).status_code == 200                 # free to move when NOT pooled ...
    for _ in range(6):                                                                                       # ... but only a few times a day
        r = client.patch("/api/me", json={"lat": 14.1}, headers=H(b[1]))
    assert r.status_code == 429


# ---------------- F9: validation gaps used to be 500s ----------------
def test_hostile_inputs_are_422_never_500(client, farmer, buyers):
    f, ft = farmer
    b, tk = buyers[0]
    li = make_listing(client, ft)
    bad = [
        ("patch", "/api/me", {"name": "x" * 100000}, ft), ("patch", "/api/me", {"lat": 9999}, ft), ("patch", "/api/me", {"farm_acres": 1e12}, ft), ("patch", "/api/me", {"farming_details": "y" * 6_000}, ft),
        ("post", "/api/listings", {"crop": "Tomato", "quantity_kg": 100, "expected_price": 1e30, "min_price": 5, "quality": "A"}, ft), ("post", "/api/listings", {"crop": "Tomato", "quantity_kg": 100, "expected_price": 100, "min_price": 5, "lat": 1000}, ft),
        ("post", "/api/listings", {"crop": "<img src=x onerror=alert(1)>", "quantity_kg": 100, "expected_price": 100, "min_price": 5}, ft), ("post", "/api/listings", {"crop": "Rice", "quantity_kg": 100, "expected_price": 100, "min_price": 5, "images": ["a"] * 50}, ft),
        ("post", f"/api/listings/{li['id']}/bids", {"term": "PICKUP", "price": 1e20, "quantity_kg": 500}, tk), ("post", f"/api/listings/{li['id']}/bids", {"term": "PICKUP", "price": "1e400", "quantity_kg": 500}, tk),
        ("post", f"/api/listings/{li['id']}/bids", {"term": "PICKUP", "price": 2000, "quantity_kg": 0.0001}, tk),
        ("get", "/api/listings?limit=-1", None, None), ("get", "/api/market/history?crop=Tomato&market=Bengaluru&weeks=-5", None, None), ("get", "/api/market/recommend?crop=Tomato&lat=nan", None, None), ("get", "/api/market/recommend?crop=Tomato&lat=1e999", None, None),
        ("post", "/api/auth/buyer/register", {"name": "Ok Name", "email": "a@b.co", "password": "StrongPass1", "buyer_type": "retailer", "phone": "9" * 40}, None),
        ("post", "/api/auth/login", {"email": "x" * 500, "password": "y" * 500}, None),
    ]
    for method, url, body, tok in bad:
        r = getattr(client, method)(url, headers=H(tok) if tok else {}, **({"json": body} if body is not None else {}))
        assert r.status_code in (400, 401, 403, 413, 422), (method, url, r.status_code, r.text[:120])


def test_oversized_body_is_413(client, farmer):
    f, ft = farmer
    r = client.post("/api/listings", content=b"{" + b'"description":"' + b"x" * 2_500_000 + b'"}', headers={**H(ft), "content-type": "application/json"})
    assert r.status_code == 413


def test_agent_ignores_absurd_numbers(client, farmer):
    f, ft = farmer
    r = client.post("/api/agent/chat", json={"text": "I want to sell " + "9" * 400 + " kg tomato at 2000 rupees"}, headers=H(ft))
    assert r.status_code == 200


# ---------------- F10: agent confirm tokens ----------------
def test_agent_confirm_token_is_single_use_and_draft_is_validated(client, farmer):
    f, ft = farmer
    r = client.post("/api/agent/chat", json={"text": "sell 500 kg tomato expected rs 2200 minimum rs 1800"}, headers=H(ft)).json()
    tok = r["action_token"]
    assert client.post("/api/agent/confirm", json={"action_token": tok}, headers=H(ft)).status_code == 200
    assert client.post("/api/agent/confirm", json={"action_token": tok}, headers=H(ft)).status_code == 409             # replay
    evil = client.post("/api/agent/chat", json={"text": "sell 500 kg tomato expected rs 2200 minimum rs 1800", "context": {"draft": {"crop": "<img src=x onerror=alert(1)>", "quality": "Z", "quantity_kg": 500, "expected_price": 2000, "min_price": 1800}}}, headers=H(ft)).json()
    assert not evil.get("action_token")                                                                                  # a forged draft never becomes a signed action
    assert client.post("/api/agent/chat", json={"text": "hi", "context": {"x": "y" * 9000}}, headers=H(ft)).status_code == 422


def test_anonymous_agent_chat_writes_nothing(client):
    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(AuditLog))
    for _ in range(5):
        client.post("/api/agent/chat", json={"text": "tomato price"})
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(AuditLog)) == before


# ---------------- F11: websocket ----------------
def test_websocket_listing_rooms_are_authorised(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    other = mk_user("farmer", name="Other", phone="9000000040")
    unverified = mk_user("buyer", name="U", email="u@x.com", verified=False, buyer_type="retailer")
    def can_join(tok, lid):
        try:
            with client.websocket_connect(f"/api/ws?token={tok}&listing={lid}") as ws:
                return ws.receive_json()["type"] == "hello"
        except Exception:
            return False
    assert can_join(ft, li["id"]) and can_join(buyers[0][1], li["id"])
    assert not can_join(other[1], li["id"]) and not can_join(unverified[1], li["id"]) and not can_join(buyers[0][1], 999999)


def test_bid_events_do_not_reveal_the_buyer(client, farmer, buyers, monkeypatch):
    from app import bidding
    seen = []
    real = bidding.queue_event
    monkeypatch.setattr(bidding, "queue_event", lambda db, room, payload: (seen.append(payload), real(db, room, payload))[1])
    f, ft = farmer
    li = make_listing(client, ft)
    b, tk = buyers[0]
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 500}, headers=H(tk))
    ev = next(e for e in seen if e["type"] == "bid")
    assert ev["bid"]["buyer_id"] is None and ev["bid"]["buyer"] == "Verified buyer"            # the broadcast carries no buyer identity (the farmer refetches names over REST)


# ---------------- F12 / F13: login ----------------
def test_login_is_throttled_and_register_rejects_weak_passwords(client, buyers):
    codes = [client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrongpass1"}).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
    for pw in ("12345678", "password", "abcdefgh", "11111111"):
        assert client.post("/api/auth/buyer/register", json={"name": "Weak One", "email": f"w{pw}@example.com", "password": pw, "buyer_type": "retailer"}).status_code == 422


def test_buyer_phone_is_not_stored_so_it_cannot_squat_a_farmer_number(client):
    r = client.post("/api/auth/buyer/register", json={"name": "Squatter", "email": "sq@example.com", "password": "StrongPass1", "buyer_type": "retailer", "phone": "9222222222"})
    assert r.status_code == 200
    code = client.post("/api/auth/otp/request", json={"phone": "9222222222"}).json()["demo_code"]
    assert client.post("/api/auth/otp/verify", json={"phone": "9222222222", "code": code}).status_code == 200     # the real owner can still sign up


# ---------------- F14: anonymous exposure ----------------
def test_anonymous_sees_only_live_lots_with_coarse_location(client, farmer):
    f, ft = farmer
    client.patch("/api/me", json={"lat": 13.93456, "lon": 75.56789}, headers=H(ft))
    make_listing(client, ft)
    draft = make_listing(client, ft, publish=False)
    anon = client.get("/api/listings?status=ALL").json()
    assert anon and all(x["status"] == "LIVE" for x in anon)
    assert client.get(f"/api/listings/{draft['id']}").status_code == 404                                              # drafts are private
    assert client.get(f"/api/listings/{draft['id']}", headers=H(ft)).status_code == 200
    mine = client.get(f"/api/listings/{anon[0]['id']}", headers=H(ft)).json()
    assert str(anon[0]["lat"]) != str(mine["lat"]) and abs(float(anon[0]["lat"]) - float(mine["lat"])) < 0.01       # others get ~1 km precision


def test_trust_score_is_not_enumerable(client, farmer, buyers):
    f, ft = farmer
    stranger = buyers[0]
    assert client.get(f"/api/users/{f}/trust", headers=H(stranger[1])).status_code == 404
    li = make_listing(client, ft)
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 500}, headers=H(stranger[1]))
    assert client.get(f"/api/users/{f}/trust", headers=H(stranger[1])).status_code == 200                              # a real counterparty can look
    assert client.get(f"/api/users/{buyers[1][0]}/trust", headers=H(stranger[1])).status_code == 404                  # but not another buyer


# ---------------- F15: uploads and headers ----------------
def test_buyers_cannot_upload_and_responses_carry_security_headers(client, farmer, buyers):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    assert client.post("/api/uploads", files={"file": ("a.png", png, "image/png")}, headers=H(buyers[0][1])).status_code == 403
    ok = client.post("/api/uploads", files={"file": ("a.png", png, "image/png")}, headers=H(farmer[1]))
    assert ok.status_code == 200
    h = client.get("/api/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer"
    up = client.get(ok.json()["url"])
    assert "sandbox" in up.headers.get("content-security-policy", "")                                                    # uploaded files can never run as pages
