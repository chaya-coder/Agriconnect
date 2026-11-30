"""Admin: users, listings, bids, transactions, points config, audit log. Every action is audited."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import transactions
from .core import require, audit, notify, queue_event, flush_events
from .db import get_db
from .models import User, Listing, Bid, Txn, AuditLog, Setting
from .routes_core import user_dict, listing_dict, txn_dict
from . import bidding

router = APIRouter(prefix="/admin")
adm = Depends(require("admin"))


class Why(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.get("/stats")
def stats(u: User = adm, db: Session = Depends(get_db)):
    c = lambda m, *w: db.scalar(select(func.count(m.id)).where(*w))
    return {"users": c(User), "farmers": c(User, User.role == "farmer"), "buyers": c(User, User.role == "buyer"),
            "unverified": c(User, User.role.in_(["buyer", "company"]), User.verified.is_(False)),
            "listings": c(Listing), "live": c(Listing, Listing.status == "LIVE"), "bids": c(Bid), "transactions": c(Txn)}


@router.get("/users")
def users(role: str | None = None, u: User = adm, db: Session = Depends(get_db)):
    q = select(User).order_by(User.id.desc())
    if role:
        q = q.where(User.role == role)
    return [user_dict(x) | {"suspended": x.suspended, "created_at": x.created_at} for x in db.execute(q.limit(300)).scalars()]


@router.post("/users/{uid}/verify")
def verify(uid: int, u: User = adm, db: Session = Depends(get_db)):
    t = db.get(User, uid)
    if not t:
        raise HTTPException(404, "User not found")
    t.verified = True
    audit(db, u.id, "verify_user", f"user:{uid}")
    notify(db, uid, "verified", "Your account is verified. You can now bid and chat.", "/")
    db.commit()
    return {"id": uid, "verified": True}


@router.post("/users/{uid}/suspend")
def suspend(uid: int, body: Why, u: User = adm, db: Session = Depends(get_db)):
    t = db.get(User, uid)
    if not t or t.role == "admin":
        raise HTTPException(404, "User not found")
    t.suspended = True
    audit(db, u.id, "suspend_user", f"user:{uid}", body.reason)
    db.commit()
    return {"id": uid, "suspended": True}


@router.post("/users/{uid}/unsuspend")
def unsuspend(uid: int, u: User = adm, db: Session = Depends(get_db)):
    t = db.get(User, uid)
    if not t:
        raise HTTPException(404, "User not found")
    t.suspended = False
    audit(db, u.id, "unsuspend_user", f"user:{uid}")
    db.commit()
    return {"id": uid, "suspended": False}


@router.get("/listings")
def listings(u: User = adm, db: Session = Depends(get_db)):
    return [listing_dict(li, db, u) | {"hidden": li.hidden} for li in db.execute(select(Listing).order_by(Listing.id.desc()).limit(300)).scalars()]


@router.post("/listings/{lid}/hide")
def hide(lid: int, body: Why, u: User = adm, db: Session = Depends(get_db)):
    li = db.get(Listing, lid)
    if not li:
        raise HTTPException(404, "Listing not found")
    li.hidden = True
    audit(db, u.id, "hide_listing", f"listing:{lid}", body.reason)
    notify(db, li.farmer_id, "listing_hidden", f"Your {li.crop} listing was hidden by admin: {body.reason}", f"/listings/{lid}")
    db.commit()
    return {"id": lid, "hidden": True}


@router.post("/listings/{lid}/unhide")
def unhide(lid: int, u: User = adm, db: Session = Depends(get_db)):
    li = db.get(Listing, lid)
    if not li:
        raise HTTPException(404, "Listing not found")
    li.hidden = False
    audit(db, u.id, "unhide_listing", f"listing:{lid}")
    db.commit()
    return {"id": lid, "hidden": False}


@router.post("/listings/{lid}/cancel")
def cancel_listing(lid: int, body: Why, u: User = adm, db: Session = Depends(get_db)):
    li = bidding.lock_listing(db, lid)
    if li.status in ("SOLD", "CANCELLED"):
        raise HTTPException(409, f"Listing already {li.status}")
    li.status = "CANCELLED"
    li.cancel_reason = body.reason
    for b in db.execute(select(Bid).where(Bid.listing_id == lid, Bid.status == "ACTIVE")).scalars():
        b.status = "VOIDED"
        b.reason = "Listing cancelled by admin"
        notify(db, b.buyer_id, "listing_cancelled", f"The {li.crop} listing was cancelled by admin.", f"/listings/{lid}")
    li.event_seq += 1
    audit(db, u.id, "cancel_listing", f"listing:{lid}", body.reason)
    notify(db, li.farmer_id, "listing_cancelled", f"Your {li.crop} listing was cancelled by admin: {body.reason}", f"/listings/{lid}")
    db.commit()
    return {"id": lid, "status": li.status}


@router.get("/bids")
def bids(listing_id: int | None = None, u: User = adm, db: Session = Depends(get_db)):
    q = select(Bid).order_by(Bid.id.desc()).limit(300)
    if listing_id:
        q = select(Bid).where(Bid.listing_id == listing_id).order_by(Bid.id.desc())
    return [bidding.bid_dict(b) | {"listing_id": b.listing_id} for b in db.execute(q).scalars()]


@router.post("/bids/{bid_id}/void")
async def void_bid(bid_id: int, body: Why, u: User = adm, db: Session = Depends(get_db)):
    b = db.get(Bid, bid_id)
    if not b:
        raise HTTPException(404, "Bid not found")
    li = bidding.lock_listing(db, b.listing_id)
    db.refresh(b)
    if b.status != "ACTIVE":
        raise HTTPException(409, f"Only ACTIVE bids can be voided (this is {b.status})")
    b.status = "VOIDED"
    b.reason = body.reason
    li.event_seq += 1
    audit(db, u.id, "void_bid", f"bid:{bid_id}", body.reason)
    notify(db, b.buyer_id, "bid_voided", f"Your bid on {li.crop} was voided by admin: {body.reason}", f"/listings/{li.id}")
    queue_event(db, f"listing:{li.id}", {"type": "voided", "seq": li.event_seq, "listing_id": li.id, "bid_id": b.id})
    db.commit()
    await flush_events(db)
    return {"id": bid_id, "status": "VOIDED"}


@router.get("/transactions")
def txns(u: User = adm, db: Session = Depends(get_db)):
    return [txn_dict(t) for t in db.execute(select(Txn).order_by(Txn.id.desc()).limit(300)).scalars()]


@router.post("/transactions/{tid}/cancel")
def cancel_txn(tid: int, body: Why, u: User = adm, db: Session = Depends(get_db)):
    t = transactions.cancel(db, tid, u, body.reason)  # refunds the wallet if already paid
    db.commit()
    return txn_dict(t)


@router.get("/audit")
def audit_log(u: User = adm, db: Session = Depends(get_db)):
    return [{"id": a.id, "actor_id": a.actor_id, "action": a.action, "target": a.target, "reason": a.reason, "created_at": a.created_at}
            for a in db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(300)).scalars()]


class SettingIn(BaseModel):
    key: str
    value: int = Field(ge=0, le=100000)


@router.get("/settings")
def get_settings(u: User = adm, db: Session = Depends(get_db)):
    from .config import POINT_RULES
    from .core import setting
    return {k: setting(db, k) for k in POINT_RULES}


@router.post("/settings")
def set_setting(body: SettingIn, u: User = adm, db: Session = Depends(get_db)):
    from .config import POINT_RULES
    if body.key not in POINT_RULES:
        raise HTTPException(422, "Unknown setting")
    row = db.get(Setting, body.key)
    if row:
        row.value = str(body.value)
    else:
        db.add(Setting(key=body.key, value=str(body.value)))
    audit(db, u.id, "set_points_rule", body.key, str(body.value))
    db.commit()
    return {"key": body.key, "value": body.value}
