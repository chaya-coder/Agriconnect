"""KrishiPool service: nearby farmers pool same-crop lots into one truckload lot, then split the sale fairly.

Rules (all enforced here, on the server):
  * join only an OPEN pool of the SAME crop whose lead is within POOL_RADIUS_KM (straight-line estimate); one membership per farmer
  * members confirm by joining; they can leave while the pool is OPEN
  * the lead locks and lists the pool when it has >= 2 members and >= POOL_MIN_KG (one truckload, editable)
  * pooled lot: quantity = sum, grade = the LOWEST declared grade (no member inflates the lot), minimum price = the HIGHEST member minimum
    (so nobody sells below their own minimum)
  * settlement: gross is split by quantity x grade factor (A 1.00, B 0.95, C 0.90 - labelled assumption); transport and handling are shared by quantity;
    amounts use largest-remainder rounding so the shares add up to the paisa
"""
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bidding
from .core import notify, audit
from .fairdeal import Assumptions, BidInput, evaluate, haversine_km
from .models import Listing, Pool, PoolMember, Txn, User

POOL_MIN_KG = Decimal(1500)
POOL_RADIUS_KM = Decimal(75)
GRADE_FACTOR = {"A": Decimal("1.00"), "B": Decimal("0.95"), "C": Decimal("0.90")}
GRADE_ORDER = {"A": 0, "B": 1, "C": 2}
CENT = Decimal("0.01")


def lock_pool(db: Session, pid: int) -> Pool:
    p = db.execute(select(Pool).where(Pool.id == pid).with_for_update()).scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Pool not found")
    return p


def total_kg(p: Pool) -> Decimal:
    return sum((m.quantity_kg for m in p.members), Decimal(0))


def distance(p: Pool, u: User) -> Decimal:
    if p.lat is None or u.lat is None:
        raise HTTPException(422, "Set your farm location in your profile so we can check you are close enough to this pool")
    return haversine_km(p.lat, p.lon, u.lat, u.lon)


def create_pool(db: Session, farmer: User, crop: str, qty: Decimal, quality: str, min_price: Decimal, harvest_date=None) -> Pool:
    f = db.execute(select(User).where(User.id == farmer.id).with_for_update()).scalar_one()      # serialises two simultaneous pool creations by the same farmer
    if f.lat is None:
        raise HTTPException(422, "Set your farm location in your profile before starting a pool")
    if db.scalar(select(PoolMember.id).join(Pool).where(PoolMember.farmer_id == f.id, Pool.status == "OPEN", Pool.crop == crop.strip().title())):
        raise HTTPException(409, "You are already in an open pool for this crop")
    p = Pool(crop=crop.strip().title(), lead_id=f.id, lat=f.lat, lon=f.lon, harvest_date=harvest_date)
    db.add(p)
    db.flush()
    db.add(PoolMember(pool_id=p.id, farmer_id=f.id, quantity_kg=qty, quality=quality, min_price=min_price))
    db.flush()
    return p


def join(db: Session, pid: int, farmer: User, qty: Decimal, quality: str, min_price: Decimal) -> Pool:
    p = lock_pool(db, pid)
    f = db.get(User, farmer.id)
    if p.status != "OPEN":
        raise HTTPException(409, f"This pool is {p.status.lower()}")
    if any(m.farmer_id == f.id for m in p.members):
        raise HTTPException(409, "You are already in this pool")
    d = distance(p, f)
    if d > POOL_RADIUS_KM:
        raise HTTPException(422, f"This pool is about {d:.0f} km away; pools are limited to {POOL_RADIUS_KM} km so one truck can collect")
    db.add(PoolMember(pool_id=p.id, farmer_id=f.id, quantity_kg=qty, quality=quality, min_price=min_price))
    db.flush()
    db.refresh(p)
    notify(db, p.lead_id, "pool_join", f"{f.name} joined your {p.crop} pool with {qty:,.0f} kg. Pool total: {total_kg(p):,.0f} kg.", "/pools")
    return p


def leave(db: Session, pid: int, farmer: User) -> Pool:
    p = lock_pool(db, pid)
    if p.status != "OPEN":
        raise HTTPException(409, "You can only leave a pool before it is listed")
    m = next((x for x in p.members if x.farmer_id == farmer.id), None)
    if not m:
        raise HTTPException(404, "You are not in this pool")
    if p.lead_id == farmer.id and len(p.members) > 1:
        raise HTTPException(409, "The pool lead cannot leave while others are in the pool; cancel the pool or ask a member to lead")
    db.delete(m)
    db.flush()
    db.refresh(p)
    if not p.members:
        p.status = "CANCELLED"
    return p


def cancel_pool(db: Session, pid: int, farmer: User) -> Pool:
    p = lock_pool(db, pid)
    if p.lead_id != farmer.id:
        raise HTTPException(403, "Only the pool lead can cancel the pool")
    if p.status != "OPEN":
        raise HTTPException(409, f"Cannot cancel a {p.status.lower()} pool")
    p.status = "CANCELLED"
    for m in p.members:
        if m.farmer_id != p.lead_id:
            notify(db, m.farmer_id, "pool_cancelled", f"The {p.crop} pool was cancelled by its lead.", "/pools")
    return p


def lock_and_list(db: Session, pid: int, farmer: User, duration_minutes: int = 120) -> Listing:
    p = lock_pool(db, pid)
    if p.lead_id != farmer.id:
        raise HTTPException(403, "Only the pool lead can list the pool")
    if p.status != "OPEN":
        raise HTTPException(409, f"This pool is already {p.status.lower()}")
    if len(p.members) < 2:
        raise HTTPException(409, "A pool needs at least 2 farmers")
    tot = total_kg(p)
    if tot < POOL_MIN_KG:
        raise HTTPException(409, f"A pool needs at least {POOL_MIN_KG:,.0f} kg (one truckload); it has {tot:,.0f} kg")
    lead = db.get(User, p.lead_id)
    grade = max((m.quality for m in p.members), key=lambda g: GRADE_ORDER[g])          # lowest declared grade
    minp = max(m.min_price for m in p.members)                                         # nobody sells below their own minimum
    li = Listing(farmer_id=lead.id, crop=p.crop, quantity_kg=tot, quality=grade, harvest_date=p.harvest_date, expected_price=(minp * Decimal("1.12")).quantize(CENT),
                 min_price=minp, state=lead.state, district=lead.district, lat=lead.lat, lon=lead.lon, images=[],
                 description=f"KrishiPool: {len(p.members)} nearby farmers pooled {tot:,.0f} kg ({p.crop}, lowest declared grade {grade}). Proceeds are split by quantity and grade.", pool_id=p.id)
    db.add(li)
    db.flush()
    bidding.publish_listing(db, li, duration_minutes)
    p.status, p.listing_id = "LISTED", li.id
    for m in p.members:
        if m.farmer_id != lead.id:
            notify(db, m.farmer_id, "pool_listed", f"Your {p.crop} pool is now live as one {tot:,.0f} kg lot. You will see your share when it sells.", f"/listings/{li.id}")
    audit(db, farmer.id, "pool_listed", f"pool:{p.id}", f"{len(p.members)} farmers, {tot} kg")
    return li


# ------------------------------------------------------------------ settlement
def allocate(total: Decimal, weights: list[Decimal]) -> list[Decimal]:
    """Largest-remainder rounding to paise so the parts add up to `total` exactly."""
    tw = sum(weights)
    raw = [total * w / tw for w in weights]
    floor = [(r / CENT).to_integral_value(rounding="ROUND_FLOOR") * CENT for r in raw]
    rest = int(((total - sum(floor)) / CENT).to_integral_value())
    order = sorted(range(len(raw)), key=lambda i: raw[i] - floor[i], reverse=True)
    for i in order[:rest]:
        floor[i] += CENT
    return floor


def shares(p: Pool, t: Txn, li: Listing, a: Assumptions | None = None) -> list[dict]:
    """Each member's statement for an accepted bid on the pooled lot."""
    a = a or Assumptions()
    members = list(p.members)
    qty = [m.quantity_kg for m in members]
    w = [m.quantity_kg * GRADE_FACTOR[m.quality] for m in members]
    buyer = t.buyer
    dist = haversine_km(li.lat, li.lon, buyer.lat, buyer.lon) if t.term == "DELIVER" and buyer.lat is not None and li.lat is not None else Decimal(0)
    ev = evaluate(BidInput(t.bid_id, buyer.name, t.price, t.quantity_kg, t.term, dist), li.quantity_kg, a)
    gross = allocate(t.amount, w)
    transport = allocate(ev["transport"], qty) if ev["transport"] else [Decimal(0)] * len(members)
    handling = allocate(ev["handling"], qty) if ev["handling"] else [Decimal(0)] * len(members)
    out = []
    for i, m in enumerate(members):
        out.append({"farmer_id": m.farmer_id, "farmer": m.farmer.name, "quantity_kg": m.quantity_kg, "quality": m.quality, "weight_pct": round(float(w[i] / sum(w) * 100), 2),
                    "gross": gross[i], "transport": transport[i], "handling": handling[i], "net": gross[i] - transport[i] - handling[i]})
    return out
