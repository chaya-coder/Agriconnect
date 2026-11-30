"""Market price data: loader + labelled synthetic demo seed.
The demo seed is SYNTHETIC (seasonal pattern + noise around realistic price levels). It is NOT real Agmarknet data.
Real data: load an Agmarknet/data.gov.in CSV with `load_csv` (columns: crop, market, state, date, modal_price, min_price, max_price, arrivals_qtl).
"""
import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import numpy as np
from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session

from .models import MarketPrice

SYNTH = "Demo seed (synthetic) - not real Agmarknet data"

MARKETS = {  # name: (state, lat, lon)
    "Bengaluru": ("Karnataka", 12.9716, 77.5946), "Shivamogga": ("Karnataka", 13.9299, 75.5681),
    "Hubballi": ("Karnataka", 15.3647, 75.1240), "Davangere": ("Karnataka", 14.4644, 75.9218),
    "Mysuru": ("Karnataka", 12.2958, 76.6394), "Kolar": ("Karnataka", 13.1360, 78.1290),
    "Nashik": ("Maharashtra", 19.9975, 73.7898), "Guntur": ("Andhra Pradesh", 16.3067, 80.4365),
}
CROPS = {  # base Rs/quintal, seasonal amplitude fraction, noise fraction, peak week-of-year, base weekly arrivals (qtl)
    "Rice": (2400, 0.05, 0.012, 20, 900), "Wheat": (2500, 0.04, 0.010, 18, 700),
    "Tomato": (2100, 0.22, 0.05, 24, 1500), "Onion": (1700, 0.20, 0.04, 44, 1800),
    "Cotton": (7000, 0.06, 0.015, 8, 500), "Sugarcane": (340, 0.03, 0.006, 10, 4000),
}


def seed_synthetic(db: Session, weeks: int = 104, seed: int = 7):
    db.execute(delete(MarketPrice).where(MarketPrice.source == SYNTH))
    rng = np.random.default_rng(seed)
    end = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end -= timedelta(days=end.weekday())
    for crop, (base, amp, noise, peak, arr) in CROPS.items():
        for mi, (m, (state, lat, lon)) in enumerate(MARKETS.items()):
            offset = 1 + (mi - 3) * 0.015
            drift = 0.0
            for w in range(weeks):
                d = end - timedelta(weeks=weeks - 1 - w)
                woy = d.isocalendar().week
                season = amp * np.cos(2 * np.pi * (woy - peak) / 52)
                drift = float(np.clip(0.85 * drift + rng.normal(0, noise), -0.2, 0.2))  # autocorrelated shocks (so history is informative)
                price = base * offset * (1 + season + drift)
                arrivals = arr * (1 - 0.6 * season) * (1 + rng.normal(0, 0.12))
                db.add(MarketPrice(crop=crop, market=m, state=state, date=d, modal_price=Decimal(str(round(price, 2))),
                                   min_price=Decimal(str(round(price * 0.93, 2))), max_price=Decimal(str(round(price * 1.07, 2))),
                                   arrivals_qtl=Decimal(str(round(max(arrivals, 10), 2))), source=SYNTH, lat=lat, lon=lon))
    db.flush()


def load_csv(db: Session, path: str, source: str):
    n = 0
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m = r["market"]
            st, lat, lon = MARKETS.get(m, (r.get("state", ""), None, None))
            db.add(MarketPrice(crop=r["crop"].title(), market=m, state=r.get("state") or st, date=datetime.fromisoformat(r["date"]).replace(tzinfo=timezone.utc),
                               modal_price=Decimal(r["modal_price"]), min_price=Decimal(r["min_price"]) if r.get("min_price") else None,
                               max_price=Decimal(r["max_price"]) if r.get("max_price") else None,
                               arrivals_qtl=Decimal(r["arrivals_qtl"]) if r.get("arrivals_qtl") else None, source=source, lat=lat, lon=lon))
            n += 1
    db.flush()
    return n
