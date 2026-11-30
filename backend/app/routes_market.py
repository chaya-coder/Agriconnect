from datetime import timedelta
from decimal import Decimal

from fastapi import Query, APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from .db import get_db
from .fairdeal import haversine_km
from .forecast import forecast_series
from .models import MarketPrice, Listing, Bid, now

router = APIRouter(prefix="/market")


def _src(db, crop):
    return db.scalar(select(MarketPrice.source).where(MarketPrice.crop == crop).limit(1)) or "none"


def _label(source: str) -> str:
    return "Demo seed" if "synthetic" in source.lower() else "Historical (snapshot)"


@router.get("/crops")
def crops(db: Session = Depends(get_db)):
    return [r[0] for r in db.execute(select(MarketPrice.crop).distinct().order_by(MarketPrice.crop))]


@router.get("/prices")
def prices(crop: str, db: Session = Depends(get_db)):
    """Latest price per market, with change vs 4 weeks and 1 year earlier."""
    latest = db.scalar(select(func.max(MarketPrice.date)).where(MarketPrice.crop == crop))
    if not latest:
        raise HTTPException(404, "No data for this crop")
    out = []
    for m in db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.date == latest).order_by(MarketPrice.modal_price.desc())).scalars():
        def at(delta):
            return db.scalar(select(MarketPrice.modal_price).where(MarketPrice.crop == crop, MarketPrice.market == m.market, MarketPrice.date <= latest - delta).order_by(MarketPrice.date.desc()).limit(1))
        p4, p52 = at(timedelta(weeks=4)), at(timedelta(weeks=52))
        pct = lambda a, b: round(float((a - b) / b * 100), 1) if b else None
        out.append({"market": m.market, "state": m.state, "modal_price": m.modal_price, "min_price": m.min_price, "max_price": m.max_price,
                    "arrivals_qtl": m.arrivals_qtl, "change_4w_pct": pct(m.modal_price, p4), "change_1y_pct": pct(m.modal_price, p52),
                    "date": m.date, "label": _label(m.source), "source": m.source})
    return {"crop": crop, "as_of": latest, "rows": out}


@router.get("/history")
def history(crop: str, market: str, weeks: int = Query(104, ge=1, le=520), db: Session = Depends(get_db)):
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == market)
                      .order_by(MarketPrice.date.desc()).limit(weeks)).scalars().all()[::-1]
    if not rows:
        raise HTTPException(404, "No data")
    cur = rows[-1]
    year = [r for r in rows if abs((r.date - (cur.date - timedelta(weeks=52))).days) <= 3]
    return {"crop": crop, "market": market, "label": _label(cur.source), "source": cur.source,
            "series": [{"date": r.date, "price": r.modal_price, "arrivals": r.arrivals_qtl} for r in rows],
            "current": cur.modal_price, "year_ago": year[0].modal_price if year else None}


@router.get("/demand")
def demand(crop: str, db: Session = Depends(get_db)):
    """Demand trend. Arrivals (supply side) from the dataset + platform listing/bid activity as a PROXY for buyer demand."""
    since = now() - timedelta(days=30)
    li = db.scalar(select(func.count(Listing.id)).where(Listing.crop == crop, Listing.created_at >= since)) or 0
    bids = db.scalar(select(func.count(Bid.id)).join(Listing, Listing.id == Bid.listing_id).where(Listing.crop == crop, Bid.created_at >= since)) or 0
    buyers = db.scalar(select(func.count(func.distinct(Bid.buyer_id))).join(Listing, Listing.id == Bid.listing_id).where(Listing.crop == crop, Bid.created_at >= since)) or 0
    arr = db.execute(select(MarketPrice.date, func.sum(MarketPrice.arrivals_qtl)).where(MarketPrice.crop == crop).group_by(MarketPrice.date).order_by(MarketPrice.date.desc()).limit(16)).all()[::-1]
    trend = None
    if len(arr) >= 8 and all(a[1] is not None for a in arr):
        recent, prior = sum(float(a[1]) for a in arr[-4:]), sum(float(a[1]) for a in arr[-8:-4])
        trend = round((recent - prior) / prior * 100, 1) if prior else None
    return {"crop": crop,
            "platform_activity_30d": {"listings": li, "bids": bids, "distinct_bidders": buyers,
                                      "label": "Proxy: demand on this platform only (small sample), not national demand"},
            "arrivals": {"series": [{"date": d, "qtl": q} for d, q in arr], "recent_4w_vs_prior_4w_pct": trend,
                         "label": _label(_src(db, crop)), "note": "Higher arrivals usually mean more supply and softer prices."}}


@router.get("/recommend")
def recommend(crop: str, quantity_kg: float = Query(1000, gt=0, le=10_000_000), lat: float | None = Query(None, ge=-90, le=90, allow_inf_nan=False), lon: float | None = Query(None, ge=-180, le=180, allow_inf_nan=False), rate: float = Query(1.5, ge=0, le=100),
              db: Session = Depends(get_db)):
    """Rank markets by estimated net price per quintal = latest modal price - straight-line transport estimate."""
    data = prices(crop, db)
    rows = []
    for r in data["rows"]:
        m = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == r["market"]).limit(1)).scalar_one()
        dist = haversine_km(lat, lon, m.lat, m.lon) if lat is not None and lon is not None else None
        transport = (dist * Decimal(str(rate))) if dist is not None else Decimal(0)
        rows.append({**r, "distance_km": dist, "transport_per_qtl": round(transport, 2), "net_per_qtl": round(r["modal_price"] - transport, 2)})
    rows.sort(key=lambda x: x["net_per_qtl"], reverse=True)
    return {"crop": crop, "quantity_kg": quantity_kg, "ranked": rows,
            "basis": "Latest modal price minus straight-line transport estimate (distance x rate per quintal-km). Estimate only.",
            "label": data["rows"][0]["label"] if data["rows"] else ""}


@router.get("/forecast")
def forecast(crop: str, market: str, kind: str = "price", db: Session = Depends(get_db)):
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == market).order_by(MarketPrice.date)).scalars().all()
    if not rows:
        raise HTTPException(404, "No data")
    if kind == "demand":
        if any(r.arrivals_qtl is None for r in rows):
            return {"supported": False, "reason": "This dataset has no arrivals column, so a demand forecast cannot be made. Platform bid activity is too sparse to forecast."}
        y = [float(r.arrivals_qtl) for r in rows]
    else:
        y = [float(r.modal_price) for r in rows]
    out = forecast_series(y, [r.date.isocalendar().week for r in rows])
    out.update({"crop": crop, "market": market, "kind": kind, "label": "Forecast", "data_label": _label(rows[-1].source),
                "last_date": rows[-1].date, "disclaimer": "Forecast, not a guarantee. Based only on past prices."})
    return out
