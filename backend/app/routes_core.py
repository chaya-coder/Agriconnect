"""Auth, profile, listings, search, bids, chat, notifications."""
import hashlib
import os
import hmac
import secrets
from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, Header
from sqlalchemy import select, or_, func, text
from sqlalchemy.orm import Session

from . import config, bidding
from .core import (current_user, require, require_verified_buyer, hash_password, check_password, make_token, user_from_token,
                   notify, audit, award, setting, points_balance, hub, flush_events, wallet_balance, queue_event, rate_limit, client_ip)
from .db import get_db, SessionLocal
from .fairdeal import BidInput, Assumptions, rank, haversine_km
from .models import User, Otp, Listing, Bid, Txn, ChatMessage, Notification, now
from .schemas import *

_RELAX = 100 if os.environ.get("DEMO_RELAX_LIMITS") == "1" else 1      # only the scripted demo/E2E start sets this; production keeps the strict limits

router = APIRouter()


def hash_code(phone: str, code: str) -> str:
    return hashlib.sha256(f"{phone}:{code}:{config.derive("otp")}".encode()).hexdigest()


def user_dict(u: User) -> dict:
    return {"id": u.id, "role": u.role, "name": u.name, "phone": u.phone, "email": u.email, "language": u.language,
            "state": u.state, "district": u.district, "lat": u.lat, "lon": u.lon, "crops": u.crops,
            "farm_acres": u.farm_acres, "farming_details": u.farming_details, "profile_complete": u.profile_complete,
            "verified": u.verified, "buyer_type": u.buyer_type, "company_name": u.company_name}


# ---------------- auth ----------------
OTP_TTL = 300          # a code is valid for 5 minutes
OTP_COOLDOWN = 20      # at least 20 s between two codes for the same number
OTP_MAX_REQUESTS = 5   # codes per number per 10 minutes
OTP_MAX_TRIES = 5      # wrong guesses per code


def deliver_otp(phone: str, code: str) -> None:
    """SMS-provider seam. The free build has NO SMS provider (it would cost money), so nothing is sent: the code is shown on
    screen and labelled as simulated. A real deployment would call its SMS gateway here and set OTP_SHOW_CODE=0."""
    return None


def _otp_error(status: int, code: str, message: str, **extra):
    raise HTTPException(status, {"code": code, "message": message, **extra})


@router.post("/auth/otp/request")
def otp_request(body: OtpRequest, request: Request, db: Session = Depends(get_db)):
    rate_limit(f"otp-ip:{client_ip(request)}", 30 * _RELAX, 600, "Too many code requests from this device. Try again later.")
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"otp:{body.phone}"})      # serialise per number: no two codes inside the cooldown
    t = now()
    recent = db.execute(select(Otp).where(Otp.phone == body.phone, Otp.expires_at > t - timedelta(seconds=OTP_TTL)).order_by(Otp.id.desc())).scalars().all()
    scripted = _RELAX > 1 and request.headers.get("x-agriconnect-dev") == "1"      # scripted E2E helpers only (demo start + header); browsers and production keep the cooldown
    if recent and not scripted:
        wait = OTP_COOLDOWN - (t - (recent[0].expires_at - timedelta(seconds=OTP_TTL))).total_seconds()
        if wait > 0:
            _otp_error(429, "cooldown", f"Please wait {int(wait) + 1} seconds before asking for another code.", retry_after=int(wait) + 1)
    if len(recent) >= OTP_MAX_REQUESTS and not scripted:
        _otp_error(429, "too_many_requests", "Too many codes requested. Please try again in a few minutes.", retry_after=300)
    for old in db.execute(select(Otp).where(Otp.phone == body.phone, Otp.used.is_(False)).with_for_update()).scalars():
        old.used = True                      # only the newest code can ever work
    code = f"{secrets.randbelow(900000) + 100000}"
    db.add(Otp(phone=body.phone, code_hash=hash_code(body.phone, code), expires_at=t + timedelta(seconds=OTP_TTL)))
    db.commit()
    deliver_otp(body.phone, code)
    out = {"sent": True, "simulated": True, "expires_in": OTP_TTL, "resend_after": OTP_COOLDOWN, "phone": body.phone,
           "notice": "SIMULATED OTP - no SMS sent. In production an SMS provider would deliver this code."}
    if os.getenv("OTP_SHOW_CODE") == "1":          # fail closed: the code is shown only when a demo environment opts in explicitly
        out["demo_code"] = code
    return out


@router.post("/auth/otp/verify")
def otp_verify(body: OtpVerify, db: Session = Depends(get_db)):
    """One endpoint for sign-in AND sign-up: a verified new number creates a free farmer account."""
    otp = db.execute(select(Otp).where(Otp.phone == body.phone).order_by(Otp.id.desc()).limit(1).with_for_update()).scalar_one_or_none()
    if not otp:
        _otp_error(400, "not_requested", "Tap “Get OTP” first to receive a code.")
    if otp.used:
        _otp_error(400, "already_used", "This code was already used. Tap “Get a new code”.")
    if otp.expires_at <= now():
        _otp_error(400, "expired", "This code has expired. Tap “Get a new code”.")
    if otp.attempts >= OTP_MAX_TRIES:
        _otp_error(429, "locked", "Too many wrong tries. Tap “Get a new code”.")
    if not hmac.compare_digest(otp.code_hash, hash_code(body.phone, body.code)):
        otp.attempts += 1
        left = OTP_MAX_TRIES - otp.attempts
        db.commit()
        _otp_error(400, "wrong", f"Wrong code. {left} {'try' if left == 1 else 'tries'} left." if left else "Wrong code. Tap “Get a new code”.", attempts_left=left)
    u = db.execute(select(User).where(User.phone == body.phone)).scalar_one_or_none()
    if u and u.role != "farmer":
        _otp_error(403, "wrong_role", f"This number belongs to a {u.role} account. Use the Buyer tab and log in with your email.")
    if u and u.suspended:
        _otp_error(403, "suspended", "This account is suspended. Please contact support.")
    otp.used = True
    new = False
    if not u:
        if body.phone.startswith("90000000") and os.getenv("ALLOW_DEV_RESET") != "1":
            _otp_error(422, "reserved", "This number range is reserved for demo accounts. Please use your own mobile number.")
        u = User(role="farmer", phone=body.phone, name=body.name.strip() or "Farmer", language=body.language, verified=True)
        db.add(u)
        db.flush()
        new = True
    db.commit()
    return {"token": make_token(u), "user": user_dict(u), "new": new, "registration_fee": 0}


@router.post("/auth/buyer/register")
def buyer_register(body: BuyerRegister, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.email == body.email.lower())):
        raise HTTPException(409, "Email already registered")
    role = "company" if body.buyer_type == "company" and body.company_name else "buyer"
    u = User(role="buyer", email=body.email.lower(), password_hash=hash_password(body.password), name=body.name,
             buyer_type=body.buyer_type, state=body.state, district=body.district,
             language=body.language, company_name=body.company_name, verified=False)
    db.add(u)
    db.commit()
    return {"token": make_token(u), "user": user_dict(u),
            "notice": "Registered. An admin must verify your account before you can bid or chat."}


_DUMMY_HASH = hash_password("not-a-real-password")


@router.post("/auth/login")
def login(body: Login, request: Request, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    rate_limit(f"login-ip:{client_ip(request)}", 40 * _RELAX, 300, "Too many sign-in attempts from this device. Try again in a few minutes.")
    rate_limit(f"login-acct:{email}", 10 * _RELAX, 900, "Too many sign-in attempts for this account. Try again in 15 minutes.")
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    ok = check_password(body.password, u.password_hash if u else _DUMMY_HASH)         # always hash: response time must not reveal whether the account exists
    if not u or not ok:
        raise HTTPException(401, "Wrong email or password")
    if u.suspended:
        raise HTTPException(403, "Account suspended")
    return {"token": make_token(u), "user": user_dict(u)}


@router.get("/me")
def me(u: User = Depends(current_user), db: Session = Depends(get_db)):
    out = user_dict(u)
    if u.role == "farmer":
        out["points"] = points_balance(db, u.id)
    if u.role == "buyer":
        out["wallet_balance"] = wallet_balance(db, u.id)
    return out


@router.patch("/me")
def update_me(body: ProfileUpdate, u: User = Depends(current_user), db: Session = Depends(get_db)):
    u = db.get(User, u.id)
    changes = body.model_dump(exclude_unset=True)
    if ("lat" in changes or "lon" in changes) and u.role == "farmer":
        # the farm location decides pool eligibility and transport estimates: no moving it while pooled, and not more than a few times a day
        from .models import Pool, PoolMember
        if db.scalar(select(PoolMember.id).join(Pool, Pool.id == PoolMember.pool_id).where(PoolMember.farmer_id == u.id, Pool.status.in_(["OPEN", "LISTED"])).limit(1)):
            raise HTTPException(409, "You cannot change your farm location while you are in a pool")
        rate_limit(f"loc:{u.id}", 5 * _RELAX, 86400, "Your farm location was changed too often today")
    for k, v in changes.items():
        setattr(u, k, v)
    awarded = 0
    if u.role == "farmer" and not u.profile_complete and u.name and u.state and u.district and u.crops and u.farm_acres:
        u.profile_complete = True
        if award(db, u.id, setting(db, "profile"), "profile", "profile", note="Profile completed"):
            awarded = setting(db, "profile")
    db.commit()
    return {"user": user_dict(u), "points_awarded": awarded}


# ---------------- listings ----------------
def listing_dict(li: Listing, db: Session, viewer: User | None = None) -> dict:
    top = db.scalar(select(func.max(Bid.price)).where(Bid.listing_id == li.id, Bid.status == "ACTIVE"))
    n = db.scalar(select(func.count(func.distinct(Bid.buyer_id))).where(Bid.listing_id == li.id, Bid.status != "VOIDED"))
    owner_or_admin = bool(viewer and (viewer.id == li.farmer_id or viewer.role == "admin"))      # others see the farm location only to ~1 km
    d = {"id": li.id, "farmer_id": li.farmer_id, "farmer": li.farmer.name, "crop": li.crop, "variety": li.variety,
         "quantity_kg": li.quantity_kg, "quality": li.quality, "quality_note": "Farmer-declared (not independently verified)",
         "harvest_date": li.harvest_date, "expected_price": li.expected_price, "state": li.state, "district": li.district,
         "lat": li.lat if owner_or_admin else (round(li.lat, 2) if li.lat is not None else None), "lon": li.lon if owner_or_admin else (round(li.lon, 2) if li.lon is not None else None), "images": li.images, "description": li.description, "status": li.status,
         "ends_at": li.ends_at, "cancel_reason": li.cancel_reason, "pool_id": li.pool_id, "highest_bid": top, "bidders": n, "created_at": li.created_at, "seq": li.event_seq}
    if viewer and (viewer.id == li.farmer_id or viewer.role == "admin"):
        d["min_price"] = li.min_price
    return d


@router.post("/listings")
def create_listing(body: ListingIn, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    if body.min_price > body.expected_price:
        raise HTTPException(422, "Minimum acceptable price cannot exceed the expected price")
    f = db.get(User, u.id)
    li = Listing(farmer_id=u.id, crop=body.crop.strip().title(), variety=body.variety, quantity_kg=body.quantity_kg,
                 quality=body.quality, harvest_date=body.harvest_date, expected_price=body.expected_price,
                 min_price=body.min_price, state=body.state or f.state, district=body.district or f.district,
                 lat=body.lat if body.lat is not None else f.lat, lon=body.lon if body.lon is not None else f.lon,
                 images=body.images[:6], description=body.description)
    db.add(li)
    db.flush()
    if body.publish:
        bidding.publish_listing(db, li, body.duration_minutes)
    db.commit()
    flush_events(db)
    return listing_dict(li, db, u)


@router.post("/listings/{lid}/publish")
def publish(lid: int, duration_minutes: int = 60, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    li = bidding.lock_listing(db, lid)
    if li.farmer_id != u.id:
        raise HTTPException(403, "Not your listing")
    bidding.publish_listing(db, li, duration_minutes)
    db.commit()
    return listing_dict(li, db, u)


@router.post("/listings/{lid}/cancel")
def cancel_listing(lid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    li = bidding.lock_listing(db, lid)
    if li.farmer_id != u.id:
        raise HTTPException(403, "Not your listing")
    if li.status not in ("DRAFT", "LIVE"):
        raise HTTPException(409, f"Cannot cancel a {li.status} listing")
    if db.scalar(select(func.count(Bid.id)).where(Bid.listing_id == li.id, Bid.status != "VOIDED")):
        raise HTTPException(409, "Cannot cancel after bids exist; reject them or contact admin")
    li.status = "CANCELLED"
    li.cancel_reason = "Cancelled by farmer"
    db.commit()
    return listing_dict(li, db, u)


@router.post("/listings/{lid}/relist")
def relist(lid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    """Leftover quantity (after a partial sale) or an unsold lot can be listed again as a new DRAFT."""
    li = db.get(Listing, lid)
    if not li or li.farmer_id != u.id:
        raise HTTPException(404, "Listing not found")
    if li.status not in ("SOLD", "UNSOLD", "ENDED"):
        raise HTTPException(409, "Only finished listings can be relisted")
    sold = db.scalar(select(func.coalesce(func.sum(Txn.quantity_kg), 0)).where(Txn.listing_id == li.id, Txn.status.notin_(["CANCELLED", "EXPIRED", "REFUNDED"]))) or 0
    left = li.quantity_kg - sold
    if left <= 0:
        raise HTTPException(409, "Nothing left to relist")
    n = Listing(farmer_id=u.id, crop=li.crop, variety=li.variety, quantity_kg=left, quality=li.quality, harvest_date=li.harvest_date,
                expected_price=li.expected_price, min_price=li.min_price, state=li.state, district=li.district, lat=li.lat,
                lon=li.lon, images=li.images, description=li.description, parent_listing_id=li.id)
    db.add(n)
    db.commit()
    return listing_dict(n, db, u)


@router.get("/listings")
def search_listings(crop: str | None = None, state: str | None = None, district: str | None = None,
                    min_qty: float | None = None, max_qty: float | None = None, quality: str | None = None,
                    min_price: float | None = None, max_price: float | None = None, status: str = "LIVE",
                    mine: bool = False, sort: str = "newest", limit: int = Query(50, ge=1, le=200),
                    db: Session = Depends(get_db), authorization: str = Header(default="")):
    viewer = None
    if authorization.lower().startswith("bearer "):
        try:
            viewer = user_from_token(db, authorization[7:])
        except HTTPException:
            viewer = None
    q = select(Listing).where(Listing.hidden.is_(False))
    if mine:
        if not viewer or viewer.role != "farmer":
            raise HTTPException(403, "Farmers only")
        q = select(Listing).where(Listing.farmer_id == viewer.id)
    else:
        visible = ["LIVE"] if not viewer else (["DRAFT", "LIVE", "ENDED", "SOLD", "UNSOLD", "CANCELLED"] if viewer.role == "admin" else ["LIVE", "ENDED", "SOLD"])
        q = q.where(Listing.status.in_(visible if status == "ALL" else [status] if status in visible else []))
    if crop:
        q = q.where(func.lower(Listing.crop).like(f"%{crop.lower()}%"))
    if state:
        q = q.where(func.lower(Listing.state) == state.lower())
    if district:
        q = q.where(func.lower(Listing.district).like(f"%{district.lower()}%"))
    if min_qty is not None:
        q = q.where(Listing.quantity_kg >= min_qty)
    if max_qty is not None:
        q = q.where(Listing.quantity_kg <= max_qty)
    if quality:
        q = q.where(Listing.quality == quality.upper())
    if min_price is not None:
        q = q.where(Listing.expected_price >= min_price)
    if max_price is not None:
        q = q.where(Listing.expected_price <= max_price)
    q = q.order_by({"price_low": Listing.expected_price.asc(), "price_high": Listing.expected_price.desc(),
                    "qty": Listing.quantity_kg.desc()}.get(sort, Listing.id.desc())).limit(limit)
    return [listing_dict(li, db, viewer) for li in db.execute(q).scalars()]


@router.get("/listings/{lid}")
def get_listing(lid: int, db: Session = Depends(get_db), authorization: str = Header(default="")):
    viewer = None
    if authorization.lower().startswith("bearer "):
        viewer = user_from_token(db, authorization[7:])
    li = db.get(Listing, lid)
    if not li or (li.hidden and not (viewer and viewer.role == "admin")):
        raise HTTPException(404, "Listing not found")
    if li.status in ("DRAFT", "CANCELLED") and not (viewer and (viewer.role == "admin" or viewer.id == li.farmer_id)):
        raise HTTPException(404, "Listing not found")
    return listing_dict(li, db, viewer)


@router.get("/listings/{lid}/book")
def book(lid: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    li = db.get(Listing, lid)
    if not li or li.hidden:
        raise HTTPException(404, "Listing not found")
    reveal = u.id == li.farmer_id or u.role == "admin"
    out = bidding.order_book(db, li, reveal_buyers=reveal)
    # buyers see only their own identity; names of rivals are hidden (blind order book)
    if u.role == "buyer":
        for t in out["book"].values():
            for b in t:
                mine = db.get(Bid, b["id"]).buyer_id == u.id
                b["mine"] = mine
    return _clean(out)


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    return o


# ---------------- bids ----------------
@router.post("/listings/{lid}/bids")
def place_bid(lid: int, body: BidIn, u: User = Depends(require_verified_buyer), db: Session = Depends(get_db)):
    b = bidding.place_bid(db, lid, u, body.term, body.price, body.quantity_kg, body.note)
    db.commit()
    flush_events(db)
    return bidding.bid_dict(b)


@router.get("/listings/{lid}/bids")
def list_bids(lid: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    li = db.get(Listing, lid)
    if not li:
        raise HTTPException(404, "Listing not found")
    q = select(Bid).where(Bid.listing_id == lid).order_by(Bid.id.desc())
    if u.id == li.farmer_id or u.role == "admin":
        return [bidding.bid_dict(b) for b in db.execute(q).scalars()]
    if u.role == "buyer":
        return [bidding.bid_dict(b) for b in db.execute(q.where(Bid.buyer_id == u.id)).scalars()]
    raise HTTPException(403, "Forbidden")


@router.post("/bids/{bid_id}/reject")
def reject(bid_id: int, body: ReasonIn, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    b = bidding.reject_bid(db, bid_id, u, body.reason)
    db.commit()
    flush_events(db)
    return bidding.bid_dict(b)


@router.post("/bids/{bid_id}/accept")
def accept(bid_id: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    t = bidding.accept_bid(db, bid_id, u)
    db.commit()
    flush_events(db)
    return {"transaction_id": t.id, "amount": t.amount, "status": t.status}


@router.get("/listings/{lid}/fairdeal")
def fairdeal(lid: int, transport_rate: Decimal | None = None, handling: Decimal | None = None, other: Decimal | None = None,
             db: Session = Depends(get_db), u: User = Depends(require("farmer"))):
    """Backend-calculated FairDeal ranking. Query params are what-if only; nothing is saved."""
    li = db.get(Listing, lid)
    if not li or li.farmer_id != u.id:
        raise HTTPException(404, "Listing not found")
    a = Assumptions()
    if transport_rate is not None:
        a.transport_rate_per_qtl_km = max(transport_rate, Decimal(0))
    if handling is not None:
        a.handling_per_qtl = max(handling, Decimal(0))
    if other is not None:
        a.other_costs = max(other, Decimal(0))
    bids = bidding.board_bids(db, li)
    inputs = [BidInput(b.id, b.buyer.name, b.price, b.quantity_kg, b.term,
                       haversine_km(li.lat, li.lon, b.buyer.lat, b.buyer.lon) if b.term == "DELIVER" else Decimal(0)) for b in bids]
    out = rank(inputs, li.quantity_kg, a)
    accepted = {b.id for b in bids if b.status == "ACCEPTED"}
    for r in out["rows"]:
        r["accepted"] = r["bid_id"] in accepted
    out["closed"] = li.status == "SOLD"
    out["source"] = "Computed by AgriConnect backend from " + ("the final bids when the lot sold" if li.status == "SOLD" else "active bids")
    out["computed_at"] = now()
    out["label"] = "Estimate"
    return out


# ---------------- transactions (views + actions) ----------------
def txn_dict(t: Txn) -> dict:
    return {"id": t.id, "listing_id": t.listing_id, "crop": t.listing.crop, "farmer": t.farmer.name, "buyer": t.buyer.name,
            "farmer_id": t.farmer_id, "buyer_id": t.buyer_id, "quantity_kg": t.quantity_kg, "price": t.price,
            "amount": t.amount, "term": t.term, "status": t.status, "receipt_no": t.receipt_no, "expires_at": t.expires_at,
            "created_at": t.created_at, "paid_at": t.paid_at, "completed_at": t.completed_at, "cancel_reason": t.cancel_reason}


@router.get("/transactions")
def my_transactions(u: User = Depends(current_user), db: Session = Depends(get_db)):
    if u.role == "admin":
        q = select(Txn)
    elif u.role == "farmer":
        q = select(Txn).where(Txn.farmer_id == u.id)
    else:
        q = select(Txn).where(Txn.buyer_id == u.id)
    return [txn_dict(t) for t in db.execute(q.order_by(Txn.id.desc())).scalars()]


@router.get("/transactions/{tid}")
def get_txn(tid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.get(Txn, tid)
    if not t or not (u.role == "admin" or u.id in (t.buyer_id, t.farmer_id)):
        raise HTTPException(404, "Transaction not found")
    return txn_dict(t)


@router.post("/transactions/{tid}/pay")
def pay_txn(tid: int, u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    from . import transactions
    t = transactions.pay(db, tid, u)
    db.commit()
    return txn_dict(t)


@router.post("/transactions/{tid}/dispatch")
def dispatch_txn(tid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    from . import transactions
    t = transactions.dispatch(db, tid, u)
    db.commit()
    return txn_dict(t)


@router.post("/transactions/{tid}/complete")
def complete_txn(tid: int, body: CompleteIn, u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    from . import transactions
    t = transactions.complete(db, tid, u, body.as_described)
    db.commit()
    return txn_dict(t)


@router.post("/transactions/{tid}/cancel")
def cancel_txn(tid: int, body: ReasonIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    from . import transactions
    t = transactions.cancel(db, tid, u, body.reason or "Cancelled")
    db.commit()
    return txn_dict(t)


# ---------------- chat (per listing, farmer <-> verified buyer) ----------------
@router.get("/listings/{lid}/chat")
def get_chat(lid: int, buyer_id: int | None = None, u: User = Depends(current_user), db: Session = Depends(get_db)):
    li = db.get(Listing, lid)
    if not li:
        raise HTTPException(404, "Listing not found")
    if u.role == "buyer":
        bid = u.id
    elif u.id == li.farmer_id:
        if not buyer_id:
            raise HTTPException(422, "buyer_id required")
        bid = buyer_id
    else:
        raise HTTPException(403, "Forbidden")
    rows = db.execute(select(ChatMessage).where(ChatMessage.listing_id == lid, ChatMessage.buyer_id == bid).order_by(ChatMessage.id)).scalars()
    return [{"id": m.id, "sender_id": m.sender_id, "text": m.text, "created_at": m.created_at, "buyer_id": m.buyer_id} for m in rows]


@router.get("/listings/{lid}/chat/threads")
def chat_threads(lid: int, u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    li = db.get(Listing, lid)
    if not li or li.farmer_id != u.id:
        raise HTTPException(404, "Listing not found")
    rows = db.execute(select(ChatMessage.buyer_id, func.count(ChatMessage.id)).where(ChatMessage.listing_id == lid).group_by(ChatMessage.buyer_id)).all()
    return [{"buyer_id": b, "buyer": db.get(User, b).name, "messages": n} for b, n in rows]


@router.post("/listings/{lid}/chat")
def send_chat(lid: int, body: ChatIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    li = db.get(Listing, lid)
    if not li or li.hidden:
        raise HTTPException(404, "Listing not found")
    if u.role == "buyer":
        if not u.verified:
            raise HTTPException(403, "Only verified buyers can chat")
        bid = u.id
    elif u.id == li.farmer_id:
        buyer = db.get(User, body.buyer_id or 0)
        if not buyer or buyer.role != "buyer" or not buyer.verified:
            raise HTTPException(422, "Valid verified buyer_id required")
        bid = buyer.id
    else:
        raise HTTPException(403, "Forbidden")
    m = ChatMessage(listing_id=lid, buyer_id=bid, sender_id=u.id, text=body.text.strip())
    db.add(m)
    other = li.farmer_id if u.role == "buyer" else bid
    notify(db, other, "chat", f"New message about {li.crop} from {u.name}", f"/listings/{lid}")
    db.commit()
    flush_events(db)
    return {"id": m.id, "text": m.text, "sender_id": u.id}


# ---------------- notifications ----------------
@router.get("/notifications")
def notifications(u: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Notification).where(Notification.user_id == u.id).order_by(Notification.id.desc()).limit(50)).scalars()
    return [{"id": n.id, "kind": n.kind, "text": n.text, "link": n.link, "read": n.read, "created_at": n.created_at} for n in rows]


@router.post("/notifications/read")
def mark_read(u: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == u.id, Notification.read.is_(False)).update({"read": True})
    db.commit()
    return {"ok": True}


# ---------------- websocket (events carry seq; client refetches on reconnect) ----------------
@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str, listing: int | None = None):
    # Authenticate, then RELEASE the DB connection immediately: a socket must never hold a pooled connection
    # (or an open transaction) for its whole lifetime.
    db = SessionLocal()
    try:
        try:
            u = user_from_token(db, token)
        except HTTPException:
            await ws.close(code=4401)
            return
        user_id = u.id
        allowed = True
        if listing:                       # a listing room is open only to the owner, admins and verified buyers (who can see the blind order book anyway)
            li = db.get(Listing, listing)
            allowed = bool(li and not li.hidden and li.status not in ("DRAFT", "CANCELLED")
                           and (u.role == "admin" or li.farmer_id == u.id or (u.role == "buyer" and u.verified)))
    finally:
        db.close()
    if not allowed:
        await ws.close(code=4403)
        return
    await ws.accept()
    rooms = [f"user:{user_id}"]
    if listing:
        rooms.append(f"listing:{listing}")
    for r in rooms:
        await hub.join(r, ws)
    await ws.send_json({"type": "hello", "rooms": rooms})
    try:
        while True:
            msg = await ws.receive_text()
            if len(msg) > 1024:           # clients never need to send anything big; refuse flooding
                await ws.close(code=1009)
                break
    except WebSocketDisconnect:
        pass
    finally:
        for r in rooms:
            hub.leave(r, ws)
