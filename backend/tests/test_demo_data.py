"""The rich demo dataset must be internally consistent and must feed every chart/report with real series."""
from decimal import Decimal as D

import pytest
from sqlalchemy import select, func

from conftest import H
from app.core import make_token
from app.db import SessionLocal
from app.models import (Bid, Listing, Notification, Order, PointsEntry, Txn, User, WalletEntry, ChatMessage, AuditLog, MarketPrice)


@pytest.fixture(autouse=True)
def demo(clean_db):
    import seed
    seed.run(inplace=False, demo=True)
    yield


def tok(email_or_phone):
    with SessionLocal() as db:
        u = db.execute(select(User).where((User.email == email_or_phone) | (User.phone == email_or_phone))).scalar_one()
        return make_token(u)


def test_volume_and_variety():
    with SessionLocal() as db:
        assert db.scalar(select(func.count(User.id)).where(User.role == "farmer")) == 6
        assert db.scalar(select(func.count(User.id)).where(User.role == "buyer")) >= 7
        assert db.scalar(select(func.count(Listing.id))) >= 30
        statuses = {s for (s,) in db.execute(select(Txn.status).distinct())}
        assert {"COMPLETED", "DISPATCHED", "PAID", "PENDING_PAYMENT", "REFUNDED", "EXPIRED", "CANCELLED"} <= statuses
        assert {s for (s,) in db.execute(select(Listing.status).distinct())} >= {"LIVE", "SOLD", "UNSOLD", "CANCELLED"}
        assert {s for (s,) in db.execute(select(Bid.status).distinct())} >= {"ACTIVE", "SUPERSEDED", "REJECTED", "ACCEPTED", "VOIDED"}
        assert {s for (s,) in db.execute(select(Order.status).distinct())} >= {"PLACED", "PACKED", "SHIPPED", "DELIVERED", "CANCELLED"}
        assert db.scalar(select(func.count(MarketPrice.id))) > 1000


def test_ledgers_are_consistent():
    with SessionLocal() as db:
        for uid in {e.user_id for e in db.execute(select(WalletEntry)).scalars()}:
            rows = db.execute(select(WalletEntry).where(WalletEntry.user_id == uid).order_by(WalletEntry.created_at, WalletEntry.id)).scalars().all()
            run = D(0)
            for r in rows:
                run += r.amount
                assert r.balance_after == run and run >= 0
        for uid in {e.user_id for e in db.execute(select(PointsEntry)).scalars()}:
            avail = db.scalar(select(func.coalesce(func.sum(PointsEntry.points), 0)).where(PointsEntry.user_id == uid, PointsEntry.status == "CONFIRMED"))
            assert avail >= 0
        for t in db.execute(select(Txn)).scalars():
            assert t.amount == (t.price * t.quantity_kg / 100).quantize(D("0.01"))
            sale = db.execute(select(PointsEntry).where(PointsEntry.ref == f"txn:{t.id}", PointsEntry.kind == "sale")).scalar_one()
            expect = {"COMPLETED": "CONFIRMED", "REFUNDED": "VOID", "EXPIRED": "VOID", "CANCELLED": "VOID"}.get(t.status, "PENDING")
            assert sale.status == expect, (t.id, t.status, sale.status)
            if t.status == "COMPLETED":
                assert t.paid_at and t.dispatched_at and t.completed_at
        for li in db.execute(select(Listing).where(Listing.status == "SOLD")).scalars():
            assert db.scalar(select(func.count(Bid.id)).where(Bid.listing_id == li.id, Bid.status == "ACCEPTED")) == 1
            assert db.scalar(select(func.count(Txn.id)).where(Txn.listing_id == li.id)) == 1


def test_every_board_lot_has_both_ladders_chat_and_photo():
    with SessionLocal() as db:
        for li in db.execute(select(Listing).where(Listing.status.in_(["LIVE", "SOLD", "UNSOLD"]))).scalars():
            terms = {t for (t,) in db.execute(select(Bid.term).where(Bid.listing_id == li.id))}
            assert terms == {"PICKUP", "DELIVER"}, li.id
            assert db.scalar(select(func.count(ChatMessage.id)).where(ChatMessage.listing_id == li.id)) >= 2
            assert li.images
        assert db.scalar(select(func.count(AuditLog.id))) >= 8


@pytest.mark.parametrize("email", ["9000000001", "9000000002", "9000000003", "9000000004", "9000000005", "9000000006"])
def test_every_farmer_analytics_have_data(client, email):
    a = client.get("/api/analytics/farmer", headers=H(tok(email))).json()
    assert sum(x["value"] for x in a["bids_per_day"]) > 0
    assert len(a["listings_by_status"]) >= 2 and a["totals"]["gross_sales"] > 0 and a["price_vs_market"]
    assert a["points_cumulative"][-1]["value"] > 0
    assert len(client.get("/api/rewards", headers=H(tok(email))).json()["history"]) >= 3
    assert client.get("/api/transactions", headers=H(tok(email))).json()
    assert client.get("/api/store/orders", headers=H(tok(email))).json()


@pytest.mark.parametrize("email", ["buyer1", "buyer2", "buyer3", "buyer5", "buyer6"])
def test_every_buyer_analytics_have_data(client, email):
    t = tok(f"{email}@agriconnect.demo")
    a = client.get("/api/analytics/buyer", headers=H(t)).json()
    assert len(a["wallet_balance_series"]) >= 4 and a["bids_by_status"] and a["spend_by_crop"] and a["totals"]["lots_won"] > 0
    w = client.get("/api/wallet", headers=H(t)).json()
    assert w["history"] and float(w["balance"]) >= 0
    assert client.get("/api/transactions", headers=H(t)).json()
    assert client.get("/api/store/orders", headers=H(t)).json()


def test_admin_and_company_reports_have_data(client):
    a = client.get("/api/analytics/admin", headers=H(tok("admin@agriconnect.demo"))).json()
    assert sum(x["value"] for x in a["bids_per_day"]) > 0 and sum(x["value"] for x in a["trade_value_per_day"]) > 0
    assert a["users_by_role"] and a["listings_by_status"] and a["transactions_by_status"] and a["volume_kg_by_crop"]
    for co in ("agrotech", "kisan", "newco"):
        c = client.get("/api/analytics/company", headers=H(tok(f"{co}@agriconnect.demo"))).json()
        assert c["revenue_by_product"] and c["units_by_product"] and c["orders_by_status"], co
        d = client.get("/api/company/dashboard", headers=H(tok(f"{co}@agriconnect.demo"))).json()
        assert d["products"] and d["offers"] and d["orders"], co
    for path in ("users", "listings", "bids", "transactions", "audit"):
        assert client.get(f"/api/admin/{path}", headers=H(tok("admin@agriconnect.demo"))).json(), path


def test_notifications_and_market_demand_populated(client):
    for u in ("9000000001", "buyer1@agriconnect.demo", "agrotech@agriconnect.demo"):
        assert len(client.get("/api/notifications", headers=H(tok(u))).json()) >= 3, u
    for crop in ("Tomato", "Onion", "Rice", "Wheat", "Cotton", "Sugarcane"):
        d = client.get(f"/api/market/demand?crop={crop}").json()
        assert d["arrivals"]["series"] and d["arrivals"]["recent_4w_vs_prior_4w_pct"] is not None


def test_sold_lot_still_shows_its_final_fairdeal_comparison(client):
    t = tok("9000000001")
    sold = [l for l in client.get("/api/listings?mine=true", headers=H(t)).json() if l["status"] == "SOLD"][0]
    fd = client.get(f"/api/listings/{sold['id']}/fairdeal", headers=H(t)).json()
    assert len(fd["rows"]) >= 2 and fd["closed"] is True and any(r["accepted"] for r in fd["rows"])
    book = client.get(f"/api/listings/{sold['id']}/book", headers=H(t)).json()
    assert book["book"]["PICKUP"] and book["book"]["DELIVER"] and book["series"]
