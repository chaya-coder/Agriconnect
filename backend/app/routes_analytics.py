"""Chart-ready analytics for dashboards and printable reports. Every series is computed from real rows; nothing is invented.
Each endpoint only returns the caller's own data (admin: platform-wide)."""
from collections import defaultdict
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from .core import current_user, require
from .db import get_db
from .models import (Bid, Listing, MarketPrice, Order, PointsEntry, Product, Txn, User, WalletEntry, now)

router = APIRouter(prefix="/analytics")
LIVE_TXN = ("PENDING_PAYMENT", "PAID", "DISPATCHED", "COMPLETED")


IST = timezone(timedelta(hours=5, minutes=30))     # every chart buckets by Indian calendar day (UTC vs the database's local zone split a day in two)


def _day(d):
    return d.astimezone(IST).date() if hasattr(d, "astimezone") and getattr(d, "tzinfo", None) else (d.date() if hasattr(d, "date") else d)


def _days(n: int):
    today = now().astimezone(IST).date()
    return [(today - timedelta(days=i)) for i in range(n - 1, -1, -1)]


def _per_day(rows, days):
    c = defaultdict(float)
    for d, v in rows:
        c[_day(d)] += float(v)
    return [{"date": d.isoformat(), "value": round(c.get(d, 0), 2)} for d in days]


def _market_avg(db: Session, crop: str):
    latest = db.scalar(select(func.max(MarketPrice.date)).where(MarketPrice.crop == crop))
    if not latest:
        return None
    v = db.scalar(select(func.avg(MarketPrice.modal_price)).where(MarketPrice.crop == crop, MarketPrice.date == latest))
    return round(float(v), 2) if v is not None else None


@router.get("/farmer")
def farmer(u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    days = _days(14)
    since = now() - timedelta(days=14)
    bids = db.execute(select(Bid.created_at, Bid.id).join(Listing, Listing.id == Bid.listing_id)
                      .where(Listing.farmer_id == u.id, Bid.created_at >= since)).all()
    by_status = dict(db.execute(select(Listing.status, func.count(Listing.id)).where(Listing.farmer_id == u.id).group_by(Listing.status)).all())
    txns = db.execute(select(Txn).where(Txn.farmer_id == u.id, Txn.status.in_(LIVE_TXN)).order_by(Txn.id)).scalars().all()
    pvm = []
    for t in txns[-8:]:
        pvm.append({"label": f"{t.listing.crop} #{t.id}", "achieved": float(t.price), "market_avg": _market_avg(db, t.listing.crop)})
    for li in db.execute(select(Listing).where(Listing.farmer_id == u.id, Listing.status == "LIVE")).scalars():  # live lots: highest bid vs market
        top = db.scalar(select(func.max(Bid.price)).where(Bid.listing_id == li.id, Bid.status == "ACTIVE"))
        if top is not None and len(pvm) < 8:
            pvm.append({"label": f"{li.crop} (live #{li.id})", "achieved": float(top), "market_avg": _market_avg(db, li.crop)})
    pts = db.execute(select(PointsEntry.created_at, PointsEntry.points).where(PointsEntry.user_id == u.id, PointsEntry.status != "VOID").order_by(PointsEntry.created_at)).all()
    cum, run, series = defaultdict(float), 0.0, []
    for d, p in pts:
        cum[_day(d)] += p
    for d in _days(30):
        run += cum.get(d, 0); series.append({"date": d.isoformat(), "value": run})
    gross = sum(float(t.amount) for t in txns)
    return {"bids_per_day": _per_day([(b[0], 1) for b in bids], days), "listings_by_status": by_status, "price_vs_market": pvm, "points_cumulative": series,
            "sales_by_status": {s: round(sum(float(t.amount) for t in txns if t.status == s), 2) for s in LIVE_TXN},
            "totals": {"gross_sales": round(gross, 2), "transactions": len(txns), "listings": sum(by_status.values()),
                       "avg_price": round(sum(float(t.price) for t in txns) / len(txns), 2) if txns else None},
            "label": "Computed from your own listings, bids and transactions"}


@router.get("/buyer")
def buyer(u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    ent = db.execute(select(WalletEntry).where(WalletEntry.user_id == u.id).order_by(WalletEntry.id)).scalars().all()
    wallet = [{"date": e.created_at.isoformat(), "value": float(e.balance_after), "kind": e.kind} for e in ent]
    status = dict(db.execute(select(Bid.status, func.count(Bid.id)).where(Bid.buyer_id == u.id).group_by(Bid.status)).all())
    spend = defaultdict(float)
    for t in db.execute(select(Txn).where(Txn.buyer_id == u.id, Txn.status.in_(LIVE_TXN))).scalars():
        spend[t.listing.crop] += float(t.amount)
    won = db.scalar(select(func.count(Txn.id)).where(Txn.buyer_id == u.id, Txn.status.in_(LIVE_TXN))) or 0
    placed = db.scalar(select(func.count(func.distinct(Bid.listing_id))).where(Bid.buyer_id == u.id)) or 0
    return {"wallet_balance_series": wallet, "bids_by_status": status, "spend_by_crop": {k: round(v, 2) for k, v in spend.items()},
            "totals": {"lots_bid_on": placed, "lots_won": won, "win_rate_pct": round(100 * won / placed, 1) if placed else None},
            "label": "Computed from your own wallet ledger, bids and transactions"}


@router.get("/admin")
def admin(u: User = Depends(require("admin")), db: Session = Depends(get_db)):
    days = _days(14); since = now() - timedelta(days=14)
    bids = db.execute(select(Bid.created_at).where(Bid.created_at >= since)).all()
    txns = db.execute(select(Txn.created_at, Txn.amount, Txn.status).where(Txn.created_at >= since)).all()
    vol = defaultdict(float)
    for crop, q in db.execute(select(Listing.crop, Listing.quantity_kg)).all():
        vol[crop] += float(q)
    return {"users_by_role": dict(db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()),
            "listings_by_status": dict(db.execute(select(Listing.status, func.count(Listing.id)).group_by(Listing.status)).all()),
            "bids_per_day": _per_day([(b[0], 1) for b in bids], days),
            "trade_value_per_day": _per_day([(t[0], t[1]) for t in txns if t[2] != "CANCELLED"], days),
            "transactions_by_status": dict(db.execute(select(Txn.status, func.count(Txn.id)).group_by(Txn.status)).all()),
            "volume_kg_by_crop": {k: round(v, 1) for k, v in sorted(vol.items(), key=lambda x: -x[1])[:8]},
            "label": "Platform-wide, computed from live database rows"}


@router.get("/company")
def company(u: User = Depends(require("company")), db: Session = Depends(get_db)):
    prods = {p.id: p for p in db.execute(select(Product).where(Product.company_id == u.id)).scalars()}
    rev, qty, red = defaultdict(float), defaultdict(int), defaultdict(int)
    stat = defaultdict(int)
    if prods:
        for o in db.execute(select(Order).where(Order.product_id.in_(prods.keys()))).scalars():
            if o.status != "CANCELLED":
                rev[prods[o.product_id].name] += float(o.total); qty[prods[o.product_id].name] += o.qty; red[prods[o.product_id].name] += o.points_used
            stat[o.status] += 1
    return {"revenue_by_product": {k: round(v, 2) for k, v in rev.items()}, "units_by_product": dict(qty), "points_redeemed_by_product": dict(red),
            "orders_by_status": dict(stat), "label": "Computed from orders for your products"}
