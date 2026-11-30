"""PriceNet forecast + WaitWise advice endpoints."""
import json
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bidding, pricenet, waitwise
from .core import current_user, rate_limit, require
from .db import get_db
from .fairdeal import Assumptions, BidInput, haversine_km, rank
from .models import Listing, MarketPrice, User

router = APIRouter()
EVID = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "pricenet_real.json"


def price_forecast(db: Session, crop: str, market: str) -> dict:
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == market).order_by(MarketPrice.date)).scalars().all()
    if not rows:
        return {"supported": False, "reason": "No price history for this crop and market."}
    y, woy = [float(r.modal_price) for r in rows], [r.date.isocalendar().week for r in rows]
    last_date, label = rows[-1].date, "Demo seed" if "synthetic" in rows[-1].source.lower() else "Historical (snapshot)"
    db.rollback()                                   # give the connection back: training takes seconds and must not hold a pool slot
    out = dict(pricenet.cached_forecast((crop, market), y, woy))
    if out.get("supported"):
        out["last_date"], out["data_label"] = last_date, label
    return out


@router.get("/pricenet/forecast")
def forecast(crop: str, market: str, db: Session = Depends(get_db), u: User = Depends(current_user)):
    rate_limit(f"pricenet:{u.id}", 30, 60, "Too many forecast requests. Please wait a minute.")
    out = price_forecast(db, crop, market)
    out.update({"crop": crop, "market": market, "label": "Forecast",
                "disclaimer": "Forecast range, not a guarantee. Based only on past prices; the screen shows the naive baseline when PriceNet does not beat it."})
    return out


@router.get("/pricenet/evidence")
def evidence():
    if not EVID.exists():
        return {"available": False}
    return {"available": True, "label": "Historical (real Agmarknet data, 2012-2016)", **json.loads(EVID.read_text(encoding="utf-8"))}


@router.get("/listings/{lid}/waitwise")
def waitwise_advice(lid: int, urgency: float = 0.3, db: Session = Depends(get_db), u: User = Depends(require("farmer"))):
    li = db.get(Listing, lid)
    if not li or li.farmer_id != u.id:
        raise HTTPException(404, "Listing not found")
    bids = [b for b in bidding.board_bids(db, li) if b.status == "ACTIVE"]
    if not bids:
        raise HTTPException(409, "WaitWise needs at least one active bid to compare with.")
    inputs = [BidInput(b.id, b.buyer.name, b.price, b.quantity_kg, b.term,
                       haversine_km(li.lat, li.lon, b.buyer.lat, b.buyer.lon) if b.term == "DELIVER" else Decimal(0)) for b in bids]
    best = max(rank(inputs, li.quantity_kg, Assumptions())["rows"], key=lambda r: r["net_per_qtl"])
    rows = db.execute(select(MarketPrice.market, MarketPrice.lat, MarketPrice.lon).where(MarketPrice.crop == li.crop).distinct()).all()
    market = min(rows, key=lambda r: float(haversine_km(li.lat, li.lon, r.lat, r.lon)) if r.lat is not None else 1e9).market if rows else None
    fc = price_forecast(db, li.crop, market) if market else None
    adv = waitwise.advise(float(best["net_per_qtl"]), li.crop, fc, urgency, waitwise.rain_probabilities(li.lat, li.lon), momentum=len(bids))
    adv.update({"listing_id": lid, "market": market, "best_bid": {"buyer": best["buyer"], "price": best["price"], "net_per_qtl": best["net_per_qtl"]}})
    if fc and fc.get("supported"):
        adv["forecast"] = {"weeks": fc["weeks"], "last_price": fc["last_price"], "shown": fc["shown"], "beats_baseline": fc["beats_baseline"],
                           "band_coverage": fc["metrics"]["band_coverage"], "chronos_used": fc["chronos_used"], "data_label": fc.get("data_label")}
    return adv


def warm(markets=("Bengaluru", "Shivamogga")):
    """Pre-compute forecasts for the common crop/market pairs in the background so the first user does not wait (runs once, low priority)."""
    from .db import SessionLocal
    db = SessionLocal()
    try:
        for crop in [r[0] for r in db.execute(select(MarketPrice.crop).distinct())]:
            for m in markets:
                try:
                    price_forecast(db, crop, m)
                except Exception:
                    pass
    finally:
        db.close()
