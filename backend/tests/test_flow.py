import concurrent.futures as cf
from decimal import Decimal as D

from conftest import H, make_listing, fund
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import WalletEntry, PointsEntry, Bid, Txn


def bid(client, tok, lid, price, qty=1000, term="PICKUP"):
    return client.post(f"/api/listings/{lid}/bids", json={"term": term, "price": price, "quantity_kg": qty}, headers=H(tok))


def test_otp_registration_is_free_and_simulated(client):
    r = client.post("/api/auth/otp/request", json={"phone": "9876543210"}).json()
    assert r["simulated"] is True
    v = client.post("/api/auth/otp/verify", json={"phone": "9876543210", "code": r["demo_code"], "name": "Asha", "language": "kn"}).json()
    assert v["new"] and v["registration_fee"] == 0 and v["user"]["language"] == "kn"
    bad = client.post("/api/auth/otp/verify", json={"phone": "9876543210", "code": "000000"})
    assert bad.status_code in (400,)


def test_ladder_rules(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    assert bid(client, t1, li["id"], 1700).status_code == 422  # below min
    assert bid(client, t1, li["id"], 1900).status_code == 200
    assert bid(client, t2, li["id"], 1902).status_code == 409  # increment
    assert bid(client, t2, li["id"], 1950).status_code == 200
    assert bid(client, t2, li["id"], 1950).status_code == 409  # price must rise
    assert bid(client, t1, li["id"], 2000).status_code == 200  # raise = new revision
    assert bid(client, t2, li["id"], 2000, term="DELIVER").status_code == 200  # separate ladder per term
    bids = client.get(f"/api/listings/{li['id']}/bids", headers=H(ft)).json()
    assert [b["status"] for b in bids if b["buyer"] == "Buyer1"].count("SUPERSEDED") == 1
    assert bid(client, t1, li["id"], 2000, qty=5000).status_code == 422


def test_unverified_buyer_cannot_bid(client, farmer):
    from conftest import mk_user
    _, ft = farmer
    li = make_listing(client, ft)
    _, tok = mk_user("buyer", name="New", email="n@x.com", verified=False, buyer_type="retailer")
    assert bid(client, tok, li["id"], 2000).status_code == 403


def test_full_trade_points_and_wallet(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), (b3, t3) = buyers
    assert bid(client, t1, li["id"], 2000).status_code == 200
    r2 = bid(client, t2, li["id"], 2100).json()
    r3 = bid(client, t3, li["id"], 2200).json()
    # reject one, buyer may rebid
    assert client.post(f"/api/bids/{r2['id']}/reject", json={"reason": "low"}, headers=H(ft)).status_code == 200
    assert bid(client, t2, li["id"], 2250).status_code == 200
    # buyer cannot accept; other farmer cannot accept
    assert client.post(f"/api/bids/{r3['id']}/accept", headers=H(t1)).status_code == 403
    acc = client.post(f"/api/bids/{r3['id']}/accept", headers=H(ft))
    assert acc.status_code == 200
    tid = acc.json()["transaction_id"]
    assert client.post(f"/api/bids/{r3['id']}/accept", headers=H(ft)).status_code == 409  # double accept
    assert bid(client, t1, li["id"], 3000).status_code == 409  # listing closed
    amount = D("2200") * D(1000) / 100
    assert D(acc.json()["amount"]) == amount
    # pending points = 1 per Rs100
    pts = client.get("/api/me", headers=H(ft)).json()["points"]
    assert pts["pending"] == int(amount // 100)
    # pay needs funds
    assert client.post(f"/api/transactions/{tid}/pay", headers=H(t3)).status_code == 402
    fund(client, t3, 30000)
    assert client.post(f"/api/transactions/{tid}/pay", headers=H(t3)).status_code == 200
    assert client.post(f"/api/transactions/{tid}/pay", headers=H(t3)).status_code == 200  # idempotent
    w = client.get("/api/wallet", headers=H(t3)).json()
    assert D(w["balance"]) == D(30000) - amount
    assert client.post(f"/api/transactions/{tid}/dispatch", headers=H(ft)).status_code == 200
    assert client.post(f"/api/transactions/{tid}/complete", json={"as_described": True}, headers=H(t3)).status_code == 200
    pts = client.get("/api/me", headers=H(ft)).json()["points"]
    assert pts["pending"] == 0 and pts["available"] >= int(amount // 100) + 20  # sale + accurate (+ listing etc.)


def test_cancel_after_payment_refunds_and_voids_points(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), *_ = buyers
    b = bid(client, t1, li["id"], 2000).json()
    tid = client.post(f"/api/bids/{b['id']}/accept", headers=H(ft)).json()["transaction_id"]
    fund(client, t1, 25000)
    client.post(f"/api/transactions/{tid}/pay", headers=H(t1))
    r = client.post(f"/api/transactions/{tid}/cancel", json={"reason": "changed mind"}, headers=H(t1))
    assert r.json()["status"] == "REFUNDED"
    assert D(client.get("/api/wallet", headers=H(t1)).json()["balance"]) == D(25000)
    assert client.get("/api/me", headers=H(ft)).json()["points"]["pending"] == 0
    with SessionLocal() as db:
        total = db.scalar(select(func.sum(WalletEntry.amount)).where(WalletEntry.user_id == b1))
        assert total == D(25000)


def test_duplicate_and_forged_callbacks(client, buyers):
    from app.routes_wallet import sign
    (b, t), *_ = buyers
    iid = client.post("/api/wallet/topup", json={"amount": 1000}, headers=H(t)).json()["intent_id"]
    sig = sign(iid, "SUCCEEDED", D("1000"))
    assert client.post("/api/wallet/callback", json={"intent_id": iid, "status": "SUCCEEDED", "amount": 1000, "signature": "bad"}).status_code == 400
    assert client.post("/api/wallet/callback", json={"intent_id": iid, "status": "SUCCEEDED", "amount": 1000, "signature": sig}).json()["duplicate"] is False
    assert client.post("/api/wallet/callback", json={"intent_id": iid, "status": "SUCCEEDED", "amount": 1000, "signature": sig}).json()["duplicate"] is True
    assert D(client.get("/api/wallet", headers=H(t)).json()["balance"]) == D(1000)


def test_concurrent_bids_keep_ladder_consistent(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft, quantity_kg=1000)
    toks = [b[1] for b in buyers]
    prices = [1900 + 5 * i for i in range(50)]

    def go(i):
        return bid(client, toks[i % 3], li["id"], prices[i]).status_code

    with cf.ThreadPoolExecutor(20) as ex:
        codes = list(ex.map(go, range(50)))
    assert set(codes) <= {200, 409}
    with SessionLocal() as db:
        active = db.execute(select(Bid).where(Bid.listing_id == li["id"], Bid.status == "ACTIVE")).scalars().all()
        assert len(active) <= 3  # at most one active per buyer per term
        assert len({(a.buyer_id, a.term) for a in active}) == len(active)


def test_concurrent_double_accept_one_sale(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    ids = [bid(client, t, li["id"], 2000 + 50 * i).json()["id"] for i, (_, t) in enumerate(buyers)]
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda i: client.post(f"/api/bids/{i}/accept", headers=H(ft)).status_code, ids * 2))
    assert res.count(200) == 1
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Txn.id))) == 1


def test_object_level_authorization(client, farmer, buyers):
    from conftest import mk_user
    f, ft = farmer
    li = make_listing(client, ft)
    _, other = mk_user("farmer", name="Other", phone="9000000002")
    assert client.post(f"/api/listings/{li['id']}/cancel", headers=H(other)).status_code == 403
    assert client.get(f"/api/listings/{li['id']}/fairdeal", headers=H(other)).status_code == 404
    (b1, t1), *_ = buyers
    assert client.get("/api/wallet", headers=H(ft)).status_code == 403  # farmers have no wallet
    assert client.get(f"/api/listings/{li['id']}").json().get("min_price") is None  # min price hidden from public


def test_fairdeal_endpoint_flags_reversal(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    bid(client, t1, li["id"], 2300, term="DELIVER")  # far buyer, higher price
    bid(client, t2, li["id"], 2200, term="PICKUP")
    out = client.get(f"/api/listings/{li['id']}/fairdeal?transport_rate=5", headers=H(ft)).json()
    assert out["label"] == "Estimate" and len(out["rows"]) == 2
