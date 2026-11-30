from decimal import Decimal as D

from conftest import H, make_listing, fund


def test_farmer_analytics_match_ledgers(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    (b1, t1), (b2, t2), _ = buyers
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 1000}, headers=H(t1))
    bid2 = client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2100, "quantity_kg": 500}, headers=H(t2)).json()
    tid = client.post(f"/api/bids/{bid2['id']}/accept", headers=H(ft)).json()["transaction_id"]
    a = client.get("/api/analytics/farmer", headers=H(ft)).json()
    assert sum(x["value"] for x in a["bids_per_day"]) == 2                        # both bids counted
    assert a["listings_by_status"] == {"SOLD": 1}
    assert a["totals"]["gross_sales"] == float(D("2100") * D("500") / 100)        # = the transaction amount
    assert a["sales_by_status"]["PENDING_PAYMENT"] == a["totals"]["gross_sales"]
    pts = client.get("/api/me", headers=H(ft)).json()["points"]
    assert a["points_cumulative"][-1]["value"] == pts["available"] + pts["pending"]   # chart end equals ledger


def test_buyer_analytics_wallet_series_ends_at_balance(client, farmer, buyers):
    f, ft = farmer
    li = make_listing(client, ft)
    b, tk = buyers[0]
    fund(client, tk, 10000)
    bid = client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2000, "quantity_kg": 100}, headers=H(tk)).json()
    tid = client.post(f"/api/bids/{bid['id']}/accept", headers=H(ft)).json()["transaction_id"]
    client.post(f"/api/transactions/{tid}/pay", headers=H(tk))
    a = client.get("/api/analytics/buyer", headers=H(tk)).json()
    assert a["wallet_balance_series"][-1]["value"] == float(client.get("/api/wallet", headers=H(tk)).json()["balance"])
    assert a["bids_by_status"] == {"ACCEPTED": 1}
    assert a["spend_by_crop"] == {"Tomato": 2000.0}
    assert a["totals"]["win_rate_pct"] == 100.0


def test_analytics_are_role_scoped(client, farmer, buyers, admin):
    f, ft = farmer; b, tk = buyers[0]
    assert client.get("/api/analytics/admin", headers=H(ft)).status_code == 403
    assert client.get("/api/analytics/farmer", headers=H(tk)).status_code == 403
    assert client.get("/api/analytics/buyer", headers=H(ft)).status_code == 403
    assert client.get("/api/analytics/farmer").status_code == 401
    ad = client.get("/api/analytics/admin", headers=H(admin[1])).json()
    assert ad["users_by_role"]["buyer"] == 3 and ad["users_by_role"]["farmer"] == 1
