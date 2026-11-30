from decimal import Decimal as D
from app.fairdeal import BidInput, Assumptions, rank, evaluate, haversine_km


def test_pickup_has_zero_transport():
    r = evaluate(BidInput(1, "A", D("2000"), D("1000"), "PICKUP", D("200")), D("1000"), Assumptions())
    assert r["transport"] == D("0.00")
    assert r["net_total"] == D("19900.00")  # 20000 - handling 10*10
    assert r["net_per_qtl"] == D("1990.00")


def test_deliver_transport_scales_with_distance_and_qty():
    r = evaluate(BidInput(1, "A", D("2000"), D("1000"), "DELIVER", D("100")), D("1000"), Assumptions())
    assert r["transport"] == D("1500.00")  # 100 km * 1.5 * 10 qtl
    assert r["net_total"] == D("18400.00")


def test_reversal_lower_price_higher_net():
    bids = [BidInput(1, "Far", D("2100"), D("1000"), "DELIVER", D("300")),
            BidInput(2, "Near", D("2000"), D("1000"), "PICKUP", D("0"))]
    out = rank(bids, D("1000"))
    assert out["rows"][0]["bid_id"] == 2 and out["rows"][0]["reversal"]
    assert out["insight"]["reversal"] and out["insight"]["best_net_bid"] == 2
    assert {r["bid_id"]: r["price_rank"] for r in out["rows"]} == {1: 1, 2: 2}


def test_unsold_quantity():
    r = evaluate(BidInput(1, "A", D("2000"), D("600"), "PICKUP"), D("1000"), Assumptions())
    assert r["unsold_kg"] == D("400")


def test_what_if_rate_changes_ranking():
    bids = [BidInput(1, "Far", D("2100"), D("1000"), "DELIVER", D("50")),
            BidInput(2, "Near", D("2000"), D("1000"), "PICKUP")]
    assert rank(bids, D("1000"))["rows"][0]["bid_id"] == 1
    assert rank(bids, D("1000"), Assumptions(transport_rate_per_qtl_km=D("5")))["rows"][0]["bid_id"] == 2


def test_haversine_bangalore_shivamogga_reasonable():
    d = haversine_km(12.9716, 77.5946, 13.9299, 75.5681)
    assert D("220") < d < D("260")
