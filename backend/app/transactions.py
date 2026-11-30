"""Transaction lifecycle: PENDING_PAYMENT -> PAID -> DISPATCHED -> COMPLETED; EXPIRED / CANCELLED / REFUNDED."""
from datetime import timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import config
from .core import wallet_post, notify, award, new_receipt, audit, setting, capped_pair_points
from .models import Txn, Listing, PointsEntry, User, now


def lock_txn(db: Session, txn_id: int) -> Txn:
    t = db.execute(select(Txn).where(Txn.id == txn_id).with_for_update()).scalar_one_or_none()
    if not t:
        raise HTTPException(404, "Transaction not found")
    return t


def pay(db: Session, txn_id: int, buyer: User) -> Txn:
    t = lock_txn(db, txn_id)
    if t.buyer_id != buyer.id:
        raise HTTPException(403, "Not your transaction")
    if t.status == "PAID":  # idempotent repeat
        return t
    if t.status != "PENDING_PAYMENT":
        raise HTTPException(409, f"Transaction is {t.status}")
    if t.expires_at <= now():
        expire(db, t)
        raise HTTPException(409, "Payment window expired")
    wallet_post(db, buyer.id, -t.amount, "PAY_BID", f"pay:{t.id}", ref=f"txn:{t.id}", note="Payment for accepted bid")
    t.status = "PAID"
    t.paid_at = now()
    t.receipt_no = new_receipt("RCPT")
    notify(db, t.farmer_id, "paid", f"Payment of Rs {t.amount} received for transaction #{t.id}. Please dispatch.", f"/transactions/{t.id}")
    notify(db, buyer.id, "payment_ok", f"Payment successful: Rs {t.amount}. Receipt {t.receipt_no}.", f"/transactions/{t.id}")
    return t


def dispatch(db: Session, txn_id: int, farmer: User) -> Txn:
    t = lock_txn(db, txn_id)
    if t.farmer_id != farmer.id:
        raise HTTPException(403, "Not your transaction")
    if t.status != "PAID":
        raise HTTPException(409, f"Transaction is {t.status}; must be PAID")
    t.status = "DISPATCHED"
    t.dispatched_at = now()
    notify(db, t.buyer_id, "dispatched", f"Your {t.listing.crop} has been dispatched/ready (#{t.id}).", f"/transactions/{t.id}")
    return t


def complete(db: Session, txn_id: int, buyer: User, as_described: bool) -> Txn:
    """Buyer confirms delivery and whether the produce was as described."""
    t = lock_txn(db, txn_id)
    if t.buyer_id != buyer.id:
        raise HTTPException(403, "Not your transaction")
    if t.status != "DISPATCHED":
        raise HTTPException(409, f"Transaction is {t.status}; must be DISPATCHED")
    t.status = "COMPLETED"
    t.completed_at = now()
    t.accurate_confirmed = as_described
    db.execute(update(PointsEntry).where(PointsEntry.kind == "sale",
                                         PointsEntry.ref == f"txn:{t.id}", PointsEntry.status == "PENDING").values(status="CONFIRMED"))
    if as_described and capped_pair_points(db, t.farmer_id, t.buyer_id, int(setting(db, "accurate")), "accurate") > 0:
        award(db, t.farmer_id, setting(db, "accurate"), "accurate", f"txn:{t.id}", note="Buyer confirmed produce as described")
    notify(db, t.farmer_id, "completed", f"Transaction #{t.id} completed. Your points are confirmed.", f"/transactions/{t.id}")
    return t


def cancel(db: Session, txn_id: int, actor: User, reason: str) -> Txn:
    """Cancel. Before dispatch a paid transaction is refunded to the buyer wallet."""
    t = lock_txn(db, txn_id)
    if actor.role != "admin" and actor.id not in (t.buyer_id, t.farmer_id):
        raise HTTPException(403, "Not your transaction")
    if t.status in ("COMPLETED", "DISPATCHED", "CANCELLED", "REFUNDED", "EXPIRED"):
        raise HTTPException(409, f"Cannot cancel a {t.status} transaction")
    was_paid = t.status == "PAID"
    if was_paid:
        wallet_post(db, t.buyer_id, t.amount, "REFUND", f"refund:{t.id}", ref=f"txn:{t.id}", note=f"Refund: {reason[:100]}")
        t.status = "REFUNDED"
        notify(db, t.buyer_id, "refund", f"Rs {t.amount} refunded to your wallet (#{t.id}).", "/wallet")
    else:
        t.status = "CANCELLED"
    t.cancel_reason = reason[:300]
    _void_pending_points(db, t)
    notify(db, t.farmer_id, "txn_cancelled", f"Transaction #{t.id} was cancelled: {reason[:100]}", f"/transactions/{t.id}")
    audit(db, actor.id, "cancel_txn", f"txn:{t.id}", reason)
    return t


def expire(db: Session, t: Txn):
    if t.status == "PENDING_PAYMENT" and t.expires_at <= now():
        t.status = "EXPIRED"
        t.cancel_reason = "Unpaid for 24 hours"
        _void_pending_points(db, t)
        notify(db, t.farmer_id, "txn_expired", f"Transaction #{t.id} expired unpaid. You may list the produce again.", f"/transactions/{t.id}")
        notify(db, t.buyer_id, "txn_expired", f"Transaction #{t.id} expired because it was not paid in 24 h.", f"/transactions/{t.id}")


def _void_pending_points(db: Session, t: Txn):
    db.execute(update(PointsEntry).where(PointsEntry.kind == "sale",
                                         PointsEntry.ref == f"txn:{t.id}", PointsEntry.status == "PENDING").values(status="VOID"))


def run_expiry(db: Session) -> int:
    """Idempotent sweeper; safe to repeat and to run after a restart."""
    from .bidding import close_if_expired
    n = 0
    for t in db.execute(select(Txn).where(Txn.status == "PENDING_PAYMENT", Txn.expires_at <= now()).with_for_update(skip_locked=True)).scalars():
        expire(db, t)
        n += 1
    for li in db.execute(select(Listing).where(Listing.status == "LIVE", Listing.ends_at <= now()).with_for_update(skip_locked=True)).scalars():
        close_if_expired(db, li)
    for li in db.execute(select(Listing).where(Listing.status == "ENDED", Listing.ends_at <= now() - timedelta(hours=config.ACCEPT_GRACE_HOURS)).with_for_update(skip_locked=True)).scalars():
        li.status = "UNSOLD"
        notify(db, li.farmer_id, "unsold", f"Your {li.crop} listing ended unsold. You can relist the leftover.", f"/listings/{li.id}")
    return n
