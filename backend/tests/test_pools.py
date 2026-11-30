from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app import pools
from app.db import SessionLocal
from app.models import Listing, Notification, PointsEntry, Pool, PoolMember
from conftest import H, fund, mk_user


def farmer_at(name, phone, lat, lon):
    return mk_user("farmer", name=name, phone=phone, state="Karnataka", district=name, lat=lat, lon=lon)


@pytest.fixture
def trio():
    a = farmer_at("Ravi", "9000000011", 13.9299, 75.5681)        # Shivamogga
    b = farmer_at("Lakshmi", "9000000012", 14.4644, 75.9218)     # Davangere (~66 km)
    c = farmer_at("Far", "9000000013", 11.0168, 76.9558)         # Coimbatore (far)
    return a, b, c


def body(q=800, g="A", mp=1800):
    return {"crop": "Tomato", "quantity_kg": q, "quality": g, "min_price": mp}


def make_ready_pool(client, trio, qa=800, qb=800, ga="A", gb="B", ma=1800, mb=1900):
    (a, ta), (b, tb), _ = trio
    pid = client.post("/api/pools", json=body(qa, ga, ma), headers=H(ta)).json()["id"]
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": qb, "quality": gb, "min_price": mb}, headers=H(tb)).status_code == 200
    return pid


def test_join_rules_same_crop_radius_and_single_membership(client, trio):
    (a, ta), (b, tb), (c, tc) = trio
    pid = client.post("/api/pools", json=body(), headers=H(ta)).json()["id"]
    r = client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 500, "quality": "B", "min_price": 1700}, headers=H(tc))
    assert r.status_code == 422 and "km away" in r.json()["detail"]                                   # Coimbatore is outside 75 km
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 500, "quality": "B", "min_price": 1700}, headers=H(tb)).status_code == 200
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 500, "quality": "B", "min_price": 1700}, headers=H(tb)).status_code == 409   # already in
    assert client.post("/api/pools", json=body(), headers=H(ta)).status_code == 409                                                                 # one open pool per crop
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 0, "quality": "B", "min_price": 1700}, headers=H(tc)).status_code == 422
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 5, "quality": "Z", "min_price": 1}, headers=H(tc)).status_code == 422


def test_farmer_without_location_cannot_pool(client):
    f = mk_user("farmer", name="NoLoc", phone="9000000020")
    assert client.post("/api/pools", json=body(), headers=H(f[1])).status_code == 422


def test_only_farmers_and_visibility_of_members(client, trio, buyers):
    (a, ta), (b, tb), (c, tc) = trio
    pid = client.post("/api/pools", json=body(), headers=H(ta)).json()["id"]
    assert client.get("/api/pools", headers=H(buyers[0][1])).status_code == 403
    near = client.get("/api/pools", headers=H(tb)).json()
    assert [p["id"] for p in near["nearby"]] == [pid] and "members" not in near["nearby"][0]          # non-members do not see who is in or their quantities
    assert client.get("/api/pools", headers=H(tc)).json()["nearby"] == []                              # out of range: not even suggested
    assert client.get(f"/api/pools/{pid}", headers=H(tc)).status_code == 404
    mine = client.get(f"/api/pools/{pid}", headers=H(ta)).json()
    assert mine["members"][0]["is_lead"] and mine["total_kg"] == 800


def test_listing_requires_truckload_two_farmers_and_lead(client, trio):
    (a, ta), (b, tb), _ = trio
    pid = client.post("/api/pools", json=body(1000), headers=H(ta)).json()["id"]
    assert "at least 2" in client.post(f"/api/pools/{pid}/list", headers=H(ta)).json()["detail"]
    client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 300, "quality": "B", "min_price": 1700}, headers=H(tb))
    assert "1,500 kg" in client.post(f"/api/pools/{pid}/list", headers=H(ta)).json()["detail"]          # 1300 kg < one truckload
    assert client.post(f"/api/pools/{pid}/list", headers=H(tb)).status_code == 403                      # members cannot list, only the lead
    client.post(f"/api/pools/{pid}/leave", headers=H(tb))
    client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 800, "quality": "B", "min_price": 1700}, headers=H(tb))
    assert client.post(f"/api/pools/{pid}/list", headers=H(ta)).status_code == 200


def test_pooled_lot_uses_lowest_grade_highest_min_price_and_sums_quantity(client, trio):
    (a, ta), (b, tb), _ = trio
    pid = make_ready_pool(client, trio, 800, 800, "A", "C", 1800, 1950)
    lid = client.post(f"/api/pools/{pid}/list", headers=H(ta)).json()["listing_id"]
    with SessionLocal() as db:
        li = db.get(Listing, lid)
        assert li.quantity_kg == D(1600) and li.quality == "C" and li.min_price == D(1950) and li.pool_id == pid and li.status == "LIVE"
        assert db.get(Pool, pid).status == "LISTED"
        assert db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == b, Notification.kind == "pool_listed")) == 1
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 5, "quality": "A", "min_price": 1}, headers=H(tb)).status_code == 409
    assert client.post(f"/api/pools/{pid}/leave", headers=H(tb)).status_code == 409                        # cannot walk away from a live lot
    assert client.post(f"/api/pools/{pid}/list", headers=H(ta)).status_code == 409                          # not twice


def test_leave_and_cancel(client, trio):
    (a, ta), (b, tb), _ = trio
    pid = client.post("/api/pools", json=body(), headers=H(ta)).json()["id"]
    client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 500, "quality": "B", "min_price": 1700}, headers=H(tb))
    assert client.post(f"/api/pools/{pid}/leave", headers=H(ta)).status_code == 409                         # lead cannot abandon members
    assert client.post(f"/api/pools/{pid}/leave", headers=H(tb)).status_code == 200
    assert client.post(f"/api/pools/{pid}/cancel", headers=H(tb)).status_code == 403
    assert client.post(f"/api/pools/{pid}/cancel", headers=H(ta)).status_code == 200
    assert client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 5, "quality": "A", "min_price": 1}, headers=H(tb)).status_code == 409


def test_allocate_adds_up_to_the_paisa():
    for total, w in [(D("10000.01"), [D(1), D(1), D(1)]), (D("999.99"), [D(800), D("760")]), (D("1"), [D(1)] * 7), (D("123456.78"), [D("800.5"), D("1200"), D("33.3")])]:
        parts = pools.allocate(total, w)
        assert sum(parts) == total and all(p >= 0 for p in parts)


def test_sale_splits_money_and_points_by_quantity_and_grade(client, trio, buyers):
    (a, ta), (b, tb), _ = trio
    pid = make_ready_pool(client, trio, 800, 800, "A", "B", 1800, 1900)
    lid = client.post(f"/api/pools/{pid}/list", headers=H(ta)).json()["listing_id"]
    bt = buyers[0][1]
    fund(client, bt, 100000)
    bid = client.post(f"/api/listings/{lid}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 1600}, headers=H(bt))
    assert bid.status_code == 200, bid.text
    tid = client.post(f"/api/bids/{bid.json()['id']}/accept", headers=H(ta)).json()["transaction_id"]
    amount = D(2000) * D(1600) / 100                                                                    # 32,000
    st = client.get(f"/api/pools/{pid}/statement", headers=H(tb)).json()
    assert st["sold"] and D(str(st["amount"])) == amount
    sh = {s["farmer"]: s for s in st["shares"]}
    wa, wb = D(800) * D("1.00"), D(800) * D("0.95")
    assert D(str(sh["Ravi"]["gross"])) + D(str(sh["Lakshmi"]["gross"])) == amount                       # exact
    assert D(str(sh["Ravi"]["gross"])) == (amount * wa / (wa + wb)).quantize(D("0.01"), rounding="ROUND_HALF_UP") or abs(D(str(sh["Ravi"]["gross"])) - amount * wa / (wa + wb)) <= D("0.01")
    assert D(str(sh["Ravi"]["gross"])) > D(str(sh["Lakshmi"]["gross"]))                                  # same quantity, better grade earns more
    assert D(str(st["total_net"])) == sum(D(str(s["net"])) for s in st["shares"])
    with SessionLocal() as db:
        rows = db.execute(select(PointsEntry).where(PointsEntry.kind == "sale", PointsEntry.ref == f"txn:{tid}")).scalars().all()
        assert {r.user_id for r in rows} == {a, b} and all(r.status == "PENDING" for r in rows)       # both members earn points on THEIR share
        assert sum(r.points for r in rows) == int(D(str(sh["Ravi"]["gross"])) // 100) + int(D(str(sh["Lakshmi"]["gross"])) // 100)
    # buyer pays, lead dispatches, buyer completes -> everyone's points confirm
    assert client.post(f"/api/transactions/{tid}/pay", headers=H(bt)).status_code == 200
    assert client.post(f"/api/transactions/{tid}/dispatch", headers=H(ta)).status_code == 200
    assert client.post(f"/api/transactions/{tid}/complete", json={"as_described": True}, headers=H(bt)).status_code == 200
    with SessionLocal() as db:
        assert all(r.status == "CONFIRMED" for r in db.execute(select(PointsEntry).where(PointsEntry.kind == "sale", PointsEntry.ref == f"txn:{tid}")).scalars())


def test_refund_voids_every_members_pending_points(client, trio, buyers):
    (a, ta), (b, tb), _ = trio
    pid = make_ready_pool(client, trio)
    lid = client.post(f"/api/pools/{pid}/list", headers=H(ta)).json()["listing_id"]
    bt = buyers[0][1]
    fund(client, bt, 100000)
    bid = client.post(f"/api/listings/{lid}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 1600}, headers=H(bt)).json()
    tid = client.post(f"/api/bids/{bid['id']}/accept", headers=H(ta)).json()["transaction_id"]
    client.post(f"/api/transactions/{tid}/pay", headers=H(bt))
    assert client.post(f"/api/transactions/{tid}/cancel", json={"reason": "changed plans"}, headers=H(bt)).status_code == 200
    with SessionLocal() as db:
        rows = db.execute(select(PointsEntry).where(PointsEntry.kind == "sale", PointsEntry.ref == f"txn:{tid}")).scalars().all()
        assert len(rows) == 2 and all(r.status == "VOID" for r in rows)


def test_statement_is_members_only_and_not_sold_yet(client, trio):
    (a, ta), (b, tb), (c, tc) = trio
    pid = make_ready_pool(client, trio)
    assert client.get(f"/api/pools/{pid}/statement", headers=H(tc)).status_code == 404
    assert client.get(f"/api/pools/{pid}/statement", headers=H(tb)).json()["sold"] is False


def test_concurrent_joins_never_duplicate_a_member(client, trio):
    (a, ta), (b, tb), _ = trio
    pid = client.post("/api/pools", json=body(), headers=H(ta)).json()["id"]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda _: client.post(f"/api/pools/{pid}/join", json={"quantity_kg": 500, "quality": "B", "min_price": 1700}, headers=H(tb)).status_code, range(8)))
    assert res.count(200) == 1 and res.count(409) == 7
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PoolMember).where(PoolMember.pool_id == pid, PoolMember.farmer_id == b)) == 1


def test_concurrent_list_creates_exactly_one_lot(client, trio):
    (a, ta), (b, tb), _ = trio
    pid = make_ready_pool(client, trio)
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda _: client.post(f"/api/pools/{pid}/list", headers=H(ta)).status_code, range(6)))
    assert res.count(200) == 1
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Listing).where(Listing.pool_id == pid)) == 1


def test_concurrent_pool_creation_by_one_farmer_makes_one_pool(client, trio):
    (a, ta), _, _ = trio
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda _: client.post("/api/pools", json=body(), headers=H(ta)).status_code, range(6)))
    assert res.count(200) == 1 and res.count(409) == 5
