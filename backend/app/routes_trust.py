"""TrustShield endpoints: admin risk queue, per-lot bid integrity for the farmer, and trust scores."""
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import trustshield
from .core import audit, current_user, require
from .db import get_db
from .models import AuditLog, Bid, Listing, Txn, User

router = APIRouter()
EVID = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "trustshield_uci.json"
LABEL = "AI flag for human review - not an accusation"


def _records(db: Session):
    bids = db.execute(select(Bid)).scalars().all()
    seller = {lid: fid for lid, fid in db.execute(select(Listing.id, Listing.farmer_id))}
    return trustshield.score_records(trustshield.record_features(bids, seller))


def _evidence():
    return json.loads(EVID.read_text(encoding="utf-8")) if EVID.exists() else None


@router.get("/admin/trustshield")
def queue(db: Session = Depends(get_db), u: User = Depends(require("admin"))):
    recs = _records(db)
    users = {x.id: x for x in db.execute(select(User).where(User.role == "buyer")).scalars()}
    lots = {li.id: li for li in db.execute(select(Listing)).scalars()}
    reviews = {}
    for a in db.execute(select(AuditLog).where(AuditLog.action == "trustshield_review").order_by(AuditLog.id)).scalars():
        reviews[a.target] = {"decision": a.reason.split("|", 1)[0], "note": a.reason.split("|", 1)[1] if "|" in a.reason else "", "at": a.created_at}
    by_buyer: dict[int, list] = {}
    for r in recs:
        by_buyer.setdefault(r["buyer_id"], []).append(r)
    rows = []
    for bid, rs in by_buyer.items():
        rs.sort(key=lambda r: -r["risk"])
        top = rs[0]
        flagged = [r for r in rs if r["level"] != "LOW"]
        if not flagged:
            continue
        b = users.get(bid)
        rows.append({"buyer_id": bid, "buyer": b.name if b else f"#{bid}", "risk": top["risk"], "level": top["level"], "flagged_lots": len(flagged), "lots_bid_on": len(rs),
                     "lots": [{"listing_id": r["listing_id"], "crop": lots[r["listing_id"]].crop, "bids": r["bids_on_lot"], "risk": r["risk"], "level": r["level"], "reasons": r["reasons"], "detectors": r["detectors"]} for r in flagged[:6]],
                     "review": reviews.get(f"user:{bid}")})
    rows.sort(key=lambda r: (-r["risk"]))
    ev = _evidence()
    return {"queue": rows, "buyers_scored": len(by_buyer), "records_scored": len(recs), "label": LABEL, "evidence": ev,
            "detectors": trustshield.DETECTORS, "basis": "Four algorithms vote on bidding patterns (UCI Shill Bidding dataset, 6,321 labelled records). Metrics are from held-out auctions of that dataset, not from this platform."}


class Review(BaseModel):
    decision: str = Field(pattern="^(cleared|watch|escalated)$")
    note: str = Field(default="", max_length=300)


@router.post("/admin/trustshield/{buyer_id}/review")
def review(buyer_id: int, body: Review, db: Session = Depends(get_db), u: User = Depends(require("admin"))):
    b = db.get(User, buyer_id)
    if not b or b.role != "buyer":
        raise HTTPException(404, "Buyer not found")
    audit(db, u.id, "trustshield_review", f"user:{buyer_id}", f"{body.decision}|{body.note}")
    db.commit()
    return {"ok": True, "decision": body.decision}


@router.get("/listings/{lid}/integrity")
def integrity(lid: int, db: Session = Depends(get_db), u: User = Depends(require("farmer"))):
    li = db.get(Listing, lid)
    if not li or li.farmer_id != u.id:
        raise HTTPException(404, "Listing not found")
    recs = [r for r in _records(db) if r["listing_id"] == lid]
    by_buyer = {r["buyer_id"]: r for r in recs}
    out = {}
    for b in db.execute(select(Bid).where(Bid.listing_id == lid)).scalars():
        r = by_buyer.get(b.buyer_id)
        if r:
            tr = trust_for(db, b.buyer)
            out[b.id] = {"level": r["level"], "reasons": r["reasons"], "trust": tr["score"], "trust_new": tr["new"], "trust_n": tr["transactions"]}
    return {"bids": out, "label": LABEL}


def _related(db: Session, a: User, b: User) -> bool:
    farmer, buyer = (a, b) if a.role == "farmer" else (b, a)
    if farmer.role != "farmer" or buyer.role != "buyer":
        return False
    return bool(db.scalar(select(Bid.id).join(Listing, Listing.id == Bid.listing_id).where(Listing.farmer_id == farmer.id, Bid.buyer_id == buyer.id).limit(1))
                or db.scalar(select(Txn.id).where(Txn.farmer_id == farmer.id, Txn.buyer_id == buyer.id).limit(1)))


def trust_for(db: Session, t: User) -> dict:
    uid = t.id
    if t.role == "buyer":
        tx = db.execute(select(Txn).where(Txn.buyer_id == uid)).scalars().all()
        good = sum(1 for x in tx if x.status in ("PAID", "DISPATCHED", "COMPLETED"))
        bad = sum(1 for x in tx if x.status == "EXPIRED" or (x.status in ("CANCELLED", "REFUNDED") and (x.cancel_reason or "")))
    else:
        tx = db.execute(select(Txn).where(Txn.farmer_id == uid)).scalars().all()
        good = sum(1 for x in tx if x.status == "COMPLETED" and x.accurate_confirmed is not False)
        bad = sum(1 for x in tx if x.status == "COMPLETED" and x.accurate_confirmed is False) + sum(1 for x in tx if x.status == "CANCELLED")
    return {"user_id": uid, "name": t.name, "role": t.role, **trustshield.trust_score(t.role, len(tx), good, bad)}


@router.get("/users/{uid}/trust")
def trust(uid: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    t = db.get(User, uid)
    if not t or t.role not in ("buyer", "farmer"):
        raise HTTPException(404, "User not found")
    # a trust score is visible to its owner, admins and counterparties only (people who have bid on / sold to each other), so ids cannot be enumerated
    if not (u.id == uid or u.role == "admin" or _related(db, u, t)):
        raise HTTPException(404, "User not found")
    return trust_for(db, t)
