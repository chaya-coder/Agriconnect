"""Bidding engine. Every mutation runs in one DB transaction with the listing row locked."""
from datetime import timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import config
from .core import (capped_pair_points, notify, audit, queue_event, award, award_daily_capped, setting, wallet_post, points_balance)
from .models import Listing, Bid, Txn, User, now

TERMS = ("PICKUP", "DELIVER")
Q = Decimal("0.01")


def lock_listing(db: Session, listing_id: int) -> Listing:
    li = db.execute(select(Listing).where(Listing.id == listing_id).with_for_update()).scalar_one_or_none()
    if not li:
        raise HTTPException(404, "Listing not found")
    return li


def close_if_expired(db: Session, li: Listing):
    """Safe to repeat: LIVE past its end becomes ENDED (accept window of 24h continues)."""
    if li.status == "LIVE" and li.ends_at and li.ends_at <= now():
        li.status = "ENDED"
        li.event_seq += 1
        queue_event(db, f"listing:{li.id}", {"type": "ended", "seq": li.event_seq, "listing_id": li.id})
        notify(db, li.farmer_id, "listing_ended", f"Bidding ended for your {li.crop}. You can still accept a bid for 24 hours.", f"/listings/{li.id}")


def top_active(db: Session, listing_id: int, term: str) -> Bid | None:
    return db.execute(select(Bid).where(Bid.listing_id == listing_id, Bid.status == "ACTIVE", Bid.term == term)
                      .order_by(Bid.price.desc(), Bid.created_at.asc(), Bid.id.asc()).limit(1)).scalar_one_or_none()


def bid_dict(b: Bid, hide_buyer: bool = False) -> dict:
    return {"id": b.id, "buyer_id": None if hide_buyer else b.buyer_id,
            "buyer": "Verified buyer" if hide_buyer else b.buyer.name,
            "buyer_type": None if hide_buyer else b.buyer.buyer_type,
            "term": b.term, "price": b.price, "quantity_kg": b.quantity_kg, "revision": b.revision,
            "status": b.status, "note": b.note, "reason": b.reason, "created_at": b.created_at}


def publish_listing(db: Session, li: Listing, duration_minutes: int = 60):
    if li.status != "DRAFT":
        raise HTTPException(409, f"Listing is {li.status}, not DRAFT")
    li.status = "LIVE"
    li.starts_at = now()
    li.ends_at = now() + timedelta(minutes=duration_minutes)
    li.event_seq += 1
    first = award_daily_capped(db, li.farmer_id, setting(db, "listing"), "listing", f"listing:{li.id}", setting(db, "listing_daily_cap"), note="Listed produce")
    return first


def place_bid(db: Session, listing_id: int, buyer: User, term: str, price: Decimal, quantity_kg: Decimal, note: str = "") -> Bid:
    if term not in TERMS:
        raise HTTPException(422, "Delivery term must be PICKUP or DELIVER")
    li = lock_listing(db, listing_id)
    close_if_expired(db, li)
    if li.hidden or li.status != "LIVE":
        raise HTTPException(409, f"Bidding is closed (listing is {li.status})")
    if li.farmer_id == buyer.id:
        raise HTTPException(403, "You cannot bid on your own listing")
    price = Decimal(price).quantize(Q)
    quantity_kg = Decimal(quantity_kg)
    if price < li.min_price:
        raise HTTPException(422, f"Bid must be at least the minimum acceptable price (Rs {li.min_price}/quintal)")
    min_qty = min(Decimal(10), li.quantity_kg)                         # no dust bids (a 0.01 kg bid cannot become a meaningful sale)
    if quantity_kg < min_qty or quantity_kg > li.quantity_kg:
        raise HTTPException(422, f"Quantity must be between {min_qty} and {li.quantity_kg} kg")
    if price > max(li.expected_price * 10, Decimal(1000)):             # absurd prices are ladder-griefing, not bids
        raise HTTPException(422, f"Bid is far above the expected price (Rs {li.expected_price}/quintal). Please check the amount.")
    top = top_active(db, li.id, term)
    if top and price < top.price + config.MIN_INCREMENT:
        raise HTTPException(409, f"Bid must beat the highest {term} bid (Rs {top.price}) by at least Rs {config.MIN_INCREMENT}. Minimum now: Rs {top.price + config.MIN_INCREMENT}")
    mine = db.execute(select(Bid).where(Bid.listing_id == li.id, Bid.buyer_id == buyer.id, Bid.term == term, Bid.status == "ACTIVE")).scalar_one_or_none()
    revision = 1
    if mine:
        if price <= mine.price:
            raise HTTPException(409, "A revised bid must be higher than your current bid (price only rises)")
        mine.status = "SUPERSEDED"
        revision = mine.revision + 1
        db.flush()
    bid = Bid(listing_id=li.id, buyer_id=buyer.id, term=term, price=price, quantity_kg=quantity_kg, revision=revision, note=note[:300])
    db.add(bid)
    db.flush()
    bid.buyer = buyer
    # outbid notifications: everyone previously active in this term below the new price
    losers = db.execute(select(Bid).where(Bid.listing_id == li.id, Bid.term == term, Bid.status == "ACTIVE",
                                          Bid.buyer_id != buyer.id, Bid.price < price)).scalars().all()
    for lb in losers:
        notify(db, lb.buyer_id, "outbid", f"You were outbid on {li.crop} (now Rs {price}/qtl, {term}).", f"/listings/{li.id}")
    notify(db, li.farmer_id, "new_bid", f"New bid on {li.crop}: Rs {price}/qtl for {quantity_kg} kg ({term}) by {buyer.name}.", f"/listings/{li.id}")
    # anti-sniping: bid in last 60 s resets clock to 60 s, max 5 times
    extended = False
    remaining = (li.ends_at - now()).total_seconds()
    if remaining <= config.AUCTION_RESET_SECONDS and li.extensions < config.AUCTION_MAX_EXTENSIONS:
        li.ends_at = now() + timedelta(seconds=config.AUCTION_RESET_SECONDS)
        li.extensions += 1
        extended = True
    li.event_seq += 1
    queue_event(db, f"listing:{li.id}", {"type": "bid", "seq": li.event_seq, "listing_id": li.id, "bid": _json(bid_dict(bid, hide_buyer=True)),
                                     "ends_at": li.ends_at.isoformat(), "extended": extended})
    return bid


def _json(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        out[k] = str(v) if isinstance(v, Decimal) else (v.isoformat() if hasattr(v, "isoformat") else v)
    return out


def reject_bid(db: Session, bid_id: int, farmer: User, reason: str = "") -> Bid:
    b = db.get(Bid, bid_id)
    if not b:
        raise HTTPException(404, "Bid not found")
    li = lock_listing(db, b.listing_id)
    if li.farmer_id != farmer.id:
        raise HTTPException(403, "Not your listing")
    db.refresh(b)
    if b.status != "ACTIVE":
        raise HTTPException(409, f"Bid is {b.status}")
    if li.status not in ("LIVE", "ENDED"):
        raise HTTPException(409, f"Listing is {li.status}")
    b.status = "REJECTED"
    b.reason = reason[:300] or None
    li.event_seq += 1
    award_daily_capped(db, farmer.id, setting(db, "respond"), "respond", f"bid:{b.id}", setting(db, "respond_daily_cap"), note="Responded to a bid")
    notify(db, b.buyer_id, "rejected", f"Your bid on {li.crop} was rejected. You may bid again.", f"/listings/{li.id}")
    queue_event(db, f"listing:{li.id}", {"type": "rejected", "seq": li.event_seq, "listing_id": li.id, "bid_id": b.id})
    return b


def accept_bid(db: Session, bid_id: int, farmer: User) -> Txn:
    b = db.get(Bid, bid_id)
    if not b:
        raise HTTPException(404, "Bid not found")
    li = lock_listing(db, b.listing_id)  # serialises double-accept and bid-during-close
    if li.farmer_id != farmer.id:
        raise HTTPException(403, "Not your listing")
    close_if_expired(db, li)
    db.refresh(b)
    if li.status == "SOLD":
        raise HTTPException(409, "Listing already sold")
    if li.status == "ENDED" and li.ends_at + timedelta(hours=config.ACCEPT_GRACE_HOURS) < now():
        li.status = "UNSOLD"
        raise HTTPException(409, "Acceptance window (24 h after end) has passed")
    if li.status not in ("LIVE", "ENDED"):
        raise HTTPException(409, f"Listing is {li.status}")
    if b.status != "ACTIVE":
        raise HTTPException(409, f"Bid is {b.status}")
    b.status = "ACCEPTED"
    li.status = "SOLD"
    li.event_seq += 1
    amount = (b.price * b.quantity_kg / config.KG_PER_QUINTAL).quantize(Q)
    txn = Txn(listing_id=li.id, bid_id=b.id, farmer_id=li.farmer_id, buyer_id=b.buyer_id, quantity_kg=b.quantity_kg,
              price=b.price, amount=amount, term=b.term, expires_at=now() + timedelta(hours=config.PAY_WINDOW_HOURS))
    db.add(txn)
    db.flush()
    # other active bids are closed (listing closed)
    others = db.execute(select(Bid).where(Bid.listing_id == li.id, Bid.status == "ACTIVE", Bid.id != b.id)).scalars().all()
    for o in others:
        o.status = "REJECTED"
        o.reason = "Listing sold to another bid"
        notify(db, o.buyer_id, "rejected", f"The {li.crop} listing was sold to another bid.", f"/listings/{li.id}")
    per = Decimal(setting(db, "sale_per_rupees"))
    if li.pool_id:        # KrishiPool lot: every member earns sale points on their own share of the sale
        from . import pools
        from .models import Pool
        for sh in pools.shares(db.get(Pool, li.pool_id), txn, li):
            pts = capped_pair_points(db, sh["farmer_id"], b.buyer_id, int(sh["gross"] // per))
            if pts > 0:
                award(db, sh["farmer_id"], int(pts), "sale", f"txn:{txn.id}", status="PENDING", note=f"Your share of a pooled sale: Rs {sh['gross']} (pending until completion)")
            if sh["farmer_id"] != farmer.id:
                notify(db, sh["farmer_id"], "pool_sold", f"Your pooled {li.crop} lot sold. Your share: Rs {sh['gross']} gross, Rs {sh['net']} after shared transport and handling (estimate).", f"/listings/{li.id}")
    else:
        pts = capped_pair_points(db, farmer.id, b.buyer_id, int(amount // per))
        if pts > 0:
            award(db, farmer.id, int(pts), "sale", f"txn:{txn.id}", status="PENDING", note=f"Sale of Rs {amount} (pending until completion)")
    award_daily_capped(db, farmer.id, setting(db, "respond"), "respond", f"bid:{b.id}", setting(db, "respond_daily_cap"), note="Responded to a bid")
    notify(db, b.buyer_id, "accepted", f"Your bid on {li.crop} was accepted! Pay Rs {amount} within {config.PAY_WINDOW_HOURS} h.", f"/transactions/{txn.id}")
    queue_event(db, f"listing:{li.id}", {"type": "accepted", "seq": li.event_seq, "listing_id": li.id, "bid_id": b.id, "transaction_id": txn.id})
    audit(db, farmer.id, "accept_bid", f"bid:{b.id}")
    return txn


CLOSED_REASON = "Listing sold to another bid"


def board_bids(db: Session, li: Listing) -> list[Bid]:
    """Bids shown on the board. Live/ended lots: active bids. A SOLD lot keeps showing its final comparison
    (the accepted bid plus the bids that were still open when it sold) instead of an empty board."""
    q = select(Bid).where(Bid.listing_id == li.id)
    if li.status == "SOLD":
        q = q.where((Bid.status.in_(["ACTIVE", "ACCEPTED"])) | ((Bid.status == "REJECTED") & (Bid.reason == CLOSED_REASON)))
    else:
        q = q.where(Bid.status == "ACTIVE")
    return db.execute(q.order_by(Bid.price.desc(), Bid.id.asc())).scalars().all()


def order_book(db: Session, li: Listing, reveal_buyers: bool) -> dict:
    """Order book: bids per delivery term (best first) plus a time series for the chart."""
    active = board_bids(db, li)
    book = {t: [bid_dict(b, hide_buyer=not reveal_buyers) for b in active if b.term == t] for t in TERMS}
    hist = db.execute(select(Bid).where(Bid.listing_id == li.id).order_by(Bid.created_at.asc(), Bid.id.asc())).scalars().all()
    series = [{"t": b.created_at.isoformat(), "price": b.price, "term": b.term, "status": b.status} for b in hist]
    return {"seq": li.event_seq, "status": li.status, "ends_at": li.ends_at, "min_price": li.min_price,
            "increment": config.MIN_INCREMENT, "book": book, "series": series}
