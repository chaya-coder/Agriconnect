import json
from datetime import timedelta
from decimal import Decimal as D

import pytest

from app import trustshield
from app.db import SessionLocal
from app.models import Bid, now
from conftest import H, make_listing, mk_user


def test_uci_evaluation_is_held_out_and_ensemble_is_useful():
    ev, thr = trustshield.evaluate(0)
    assert ev["records"] == 6321 and ev["shill_records"] == 675 and ev["auctions"] == 807
    e = ev["detectors"]["ensemble"]
    assert e["roc_auc"] > 0.95 and e["recall"] > 0.8 and e["precision"] > 0.6                 # measured on auctions the models never saw
    assert set(ev["detectors"]) == {"iforest", "ocsvm", "lof", "gbm", "ensemble"} and 0 < thr < 1
    assert ev["test_records"] < ev["records"] * 0.4


def test_every_detector_beats_chance_on_held_out_auctions():
    ev, _ = trustshield.evaluate(1)
    for k in ("iforest", "ocsvm", "lof", "gbm"):
        assert ev["detectors"][k]["roc_auc"] > 0.85, k


def test_features_and_reasons_for_a_self_outbidding_pattern(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    for p in (1900, 1920, 1940, 1960, 1980):                       # buyer 1 outbids ITSELF (rejected by the ladder? no: price rises, only same-buyer)
        client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": p, "quantity_kg": 500}, headers=H(t1))
    with SessionLocal() as db:
        bids = db.query(Bid).all()
        recs = trustshield.record_features(bids, {li["id"]: f})
    r = next(x for x in recs if x["buyer_id"] == b1)
    assert r["bids_on_lot"] == 5 and r["features"][1] == 1.0 and r["features"][2] == 1.0 and r["features"][0] == 1.0
    assert any("raised its own bid" in x for x in r["reasons"])


def test_single_bid_never_flags_and_no_reason_no_flag(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 500}, headers=H(t1))
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2100, "quantity_kg": 500}, headers=H(t2))
    with SessionLocal() as db:
        recs = trustshield.score_records(trustshield.record_features(db.query(Bid).all(), {li["id"]: f}))
    assert all(r["level"] == "LOW" for r in recs)


def test_admin_queue_review_and_role_scoping(client, farmer, buyers, admin):
    f, ft = farmer
    a, at = admin
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 500}, headers=H(t2))
    for p in (2010, 2030, 2050, 2070, 2090):
        client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": p, "quantity_kg": 500}, headers=H(t1))
    assert client.get("/api/admin/trustshield", headers=H(ft)).status_code == 403
    assert client.get("/api/admin/trustshield", headers=H(t1)).status_code == 403
    q = client.get("/api/admin/trustshield", headers=H(at)).json()
    assert "not an accusation" in q["label"] and q["evidence"]["records"] == 6321
    row = next(x for x in q["queue"] if x["buyer_id"] == b1)
    assert row["level"] in ("MEDIUM", "HIGH") and row["lots"][0]["reasons"] and set(row["lots"][0]["detectors"]) == {"iforest", "ocsvm", "lof", "gbm"}
    assert client.post(f"/api/admin/trustshield/{b1}/review", json={"decision": "bogus"}, headers=H(at)).status_code == 422
    assert client.post(f"/api/admin/trustshield/{f}/review", json={"decision": "cleared"}, headers=H(at)).status_code == 404   # not a buyer
    assert client.post(f"/api/admin/trustshield/{b1}/review", json={"decision": "watch", "note": "talk to buyer"}, headers=H(at)).status_code == 200
    q2 = client.get("/api/admin/trustshield", headers=H(at)).json()
    assert next(x for x in q2["queue"] if x["buyer_id"] == b1)["review"]["decision"] == "watch"
    logs = client.get("/api/admin/audit", headers=H(at)).json()
    assert any(l["action"] == "trustshield_review" for l in logs)


def test_integrity_endpoint_is_owner_only(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    b, tk = buyers[0]
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 500}, headers=H(tk))
    r = client.get(f"/api/listings/{li['id']}/integrity", headers=H(ft))
    assert r.status_code == 200 and r.json()["bids"]
    assert client.get(f"/api/listings/{li['id']}/integrity", headers=H(tk)).status_code == 403
    other = mk_user("farmer", name="Other", phone="9000000099")
    assert client.get(f"/api/listings/{li['id']}/integrity", headers=H(other[1])).status_code == 404


def test_trust_score_is_transparent_and_new_users_are_neutral(client, farmer, buyers):
    f, ft = farmer
    b, tk = buyers[0]
    t = client.get(f"/api/users/{b}/trust", headers=H(tk)).json()
    assert t["score"] == 75 and t["new"] is True and t["transactions"] == 0          # prior 3 good + 1 bad
    assert trustshield.trust_score("buyer", 10, 10, 0)["score"] == round(100 * 13 / 14)
    assert trustshield.trust_score("buyer", 10, 2, 8)["score"] < 40
    assert client.get(f"/api/users/{b}/trust").status_code in (401, 403)
