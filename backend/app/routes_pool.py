"""KrishiPool endpoints (farmers only)."""
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import pools
from .core import flush_events, require
from .db import get_db
from .fairdeal import haversine_km
from .models import Listing, Pool, PoolMember, Txn, User
from .schemas import Price

router = APIRouter()


class PoolIn(BaseModel):
    crop: str = Field(min_length=2, max_length=60, pattern=r"^[^<>&`{}]+$")
    quantity_kg: Decimal = Field(ge=1, le=50_000, max_digits=12, decimal_places=2)      # one farmer's contribution to a truckload
    quality: str = Field(default="B", pattern="^[ABC]$")
    min_price: Price
    harvest_date: datetime | None = None


class JoinIn(BaseModel):
    quantity_kg: Decimal = Field(ge=1, le=50_000, max_digits=12, decimal_places=2)
    quality: str = Field(default="B", pattern="^[ABC]$")
    min_price: Price


def pool_dict(db: Session, p: Pool, viewer: User, detail: bool = True) -> dict:
    tot = pools.total_kg(p)
    mine = next((m for m in p.members if m.farmer_id == viewer.id), None)
    lead = db.get(User, p.lead_id)
    d = {"id": p.id, "crop": p.crop, "status": p.status, "lead": lead.name, "lead_district": lead.district, "is_lead": p.lead_id == viewer.id, "is_member": bool(mine),
         "member_count": len(p.members), "total_kg": tot, "min_kg": pools.POOL_MIN_KG, "truckload_reached": tot >= pools.POOL_MIN_KG, "radius_km": pools.POOL_RADIUS_KM,
         "listing_id": p.listing_id, "created_at": p.created_at, "grade": max((m.quality for m in p.members), key=lambda g: pools.GRADE_ORDER[g]) if p.members else None,
         "pool_min_price": max((m.min_price for m in p.members), default=None),
         "distance_km": haversine_km(p.lat, p.lon, viewer.lat, viewer.lon) if p.lat is not None and viewer.lat is not None else None}
    if mine or p.lead_id == viewer.id:      # only members see who else is in the pool and what they contribute
        d["members"] = [{"farmer": m.farmer.name, "district": m.farmer.district, "quantity_kg": m.quantity_kg, "quality": m.quality, "min_price": m.min_price, "is_lead": m.farmer_id == p.lead_id,
                         "share_pct": round(float(m.quantity_kg * pools.GRADE_FACTOR[m.quality] / sum(x.quantity_kg * pools.GRADE_FACTOR[x.quality] for x in p.members) * 100), 1)} for m in p.members]
    return d


@router.get("/pools")
def my_and_nearby(u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    me = db.get(User, u.id)
    all_pools = db.execute(select(Pool).where(Pool.status.in_(["OPEN", "LISTED"])).order_by(Pool.id.desc())).scalars().all()
    mine = [p for p in all_pools if any(m.farmer_id == me.id for m in p.members)]
    nearby = []
    for p in all_pools:
        if p.status != "OPEN" or p in mine or p.lat is None or me.lat is None:
            continue
        if haversine_km(p.lat, p.lon, me.lat, me.lon) <= pools.POOL_RADIUS_KM:
            nearby.append(p)
    return {"mine": [pool_dict(db, p, me) for p in mine], "nearby": [pool_dict(db, p, me) for p in nearby],
            "rules": {"min_kg": pools.POOL_MIN_KG, "radius_km": pools.POOL_RADIUS_KM, "grade_factor": pools.GRADE_FACTOR,
                      "note": "Distances are straight-line estimates. The pooled lot uses the lowest declared grade and the highest member minimum price. Shares are estimates until the sale completes."}}


@router.post("/pools")
def create(body: PoolIn, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    p = pools.create_pool(db, u, body.crop, body.quantity_kg, body.quality, body.min_price, body.harvest_date)
    db.commit()
    return pool_dict(db, p, u)


@router.post("/pools/{pid}/join")
def join(pid: int, body: JoinIn, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    p = pools.join(db, pid, u, body.quantity_kg, body.quality, body.min_price)
    db.commit()
    return pool_dict(db, p, u)


@router.post("/pools/{pid}/leave")
def leave(pid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    p = pools.leave(db, pid, u)
    db.commit()
    return {"ok": True, "status": p.status}


@router.post("/pools/{pid}/cancel")
def cancel(pid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    p = pools.cancel_pool(db, pid, u)
    db.commit()
    return {"ok": True, "status": p.status}


@router.post("/pools/{pid}/list")
def list_pool(pid: int, duration_minutes: int = 120, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    li = pools.lock_and_list(db, pid, u, min(max(duration_minutes, 15), 7 * 24 * 60))
    db.commit()
    flush_events(db)
    return {"listing_id": li.id}


@router.get("/pools/{pid}")
def get_pool(pid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    p = db.get(Pool, pid)
    me = db.get(User, u.id)
    if not p:
        raise HTTPException(404, "Pool not found")
    if p.status == "OPEN" and not any(m.farmer_id == me.id for m in p.members) and (p.lat is None or me.lat is None or haversine_km(p.lat, p.lon, me.lat, me.lon) > pools.POOL_RADIUS_KM):
        raise HTTPException(404, "Pool not found")
    return pool_dict(db, p, me)


@router.get("/pools/{pid}/statement")
def statement(pid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    """Each member's estimated share once the pooled lot is sold (members only)."""
    p = db.get(Pool, pid)
    if not p or not any(m.farmer_id == u.id for m in p.members):
        raise HTTPException(404, "Pool not found")
    t = db.execute(select(Txn).where(Txn.listing_id == p.listing_id)).scalars().first() if p.listing_id else None
    if not t:
        return {"sold": False, "message": "The pooled lot has not sold yet."}
    li = db.get(Listing, p.listing_id)
    sh = pools.shares(p, t, li)
    return {"sold": True, "transaction_id": t.id, "status": t.status, "amount": t.amount, "shares": sh, "total_net": sum(x["net"] for x in sh),
            "label": "Estimate", "basis": "Gross split by quantity x grade factor; transport and handling shared by quantity (straight-line distance estimate)."}
