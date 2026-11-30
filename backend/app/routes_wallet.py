"""Buyer wallet. NO external payment gateway: top-ups go through an in-app SANDBOX simulator that
issues an HMAC-signed callback to our own verifier. Nothing real is charged."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config

SANDBOX_DAILY_LIMIT = Decimal(200_000) * (100 if os.environ.get("DEMO_RELAX_LIMITS") == "1" else 1)      # relaxed only for the scripted demo/E2E start
from .core import require, wallet_post, wallet_balance, notify, new_receipt
from .db import get_db
from .models import User, WalletEntry, PaymentIntent
from .schemas import TopupIn, CallbackIn

router = APIRouter(prefix="/wallet")
LABEL = "SANDBOX - simulated payment, no real money moves"


def sign(intent_id: int, status: str, amount: Decimal) -> str:
    msg = f"{intent_id}|{status}|{Decimal(amount).quantize(Decimal('0.01'))}".encode()
    return hmac.new(config.PAYMENT_SECRET.encode(), msg, hashlib.sha256).hexdigest()


def entry_dict(e: WalletEntry) -> dict:
    return {"id": e.id, "amount": e.amount, "kind": e.kind, "ref": e.ref, "balance_after": e.balance_after,
            "note": e.note, "created_at": e.created_at}


@router.get("")
def wallet(u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    rows = db.execute(select(WalletEntry).where(WalletEntry.user_id == u.id).order_by(WalletEntry.id.desc()).limit(100)).scalars()
    bal = wallet_balance(db, u.id)
    return {"balance": bal, "low_balance": bal < config.LOW_BALANCE, "low_threshold": config.LOW_BALANCE,
            "history": [entry_dict(e) for e in rows], "label": LABEL}


@router.post("/topup")
def create_topup(body: TopupIn, u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    db.execute(select(User.id).where(User.id == u.id).with_for_update())               # serialise: the daily limit below cannot be raced
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    today = db.scalar(select(func.coalesce(func.sum(PaymentIntent.amount), 0)).where(PaymentIntent.user_id == u.id, PaymentIntent.created_at >= since)) or 0
    if Decimal(today) + body.amount > SANDBOX_DAILY_LIMIT:
        raise HTTPException(422, f"Sandbox limit: at most Rs {SANDBOX_DAILY_LIMIT:,.0f} of test funds per 24 hours (no real money is involved).")
    pi = PaymentIntent(user_id=u.id, amount=body.amount)
    db.add(pi)
    db.commit()
    return {"intent_id": pi.id, "amount": pi.amount, "label": LABEL}


def apply_callback(db: Session, intent_id: int, status: str, amount: Decimal, signature: str) -> dict:
    """Server-side verification of the signed callback. Duplicates are ignored (idempotent)."""
    if not hmac.compare_digest(sign(intent_id, status, amount), signature):
        raise HTTPException(400, "Invalid payment signature")
    pi = db.execute(select(PaymentIntent).where(PaymentIntent.id == intent_id).with_for_update()).scalar_one_or_none()
    if not pi:
        raise HTTPException(404, "Unknown payment")
    if Decimal(amount) != pi.amount:
        raise HTTPException(400, "Amount mismatch")
    if pi.status != "CREATED":
        return {"duplicate": True, "status": pi.status, "receipt_no": pi.receipt_no}
    if status != "SUCCEEDED":
        pi.status = "FAILED"
        return {"duplicate": False, "status": "FAILED"}
    pi.status = "SUCCEEDED"
    pi.receipt_no = new_receipt("TOPUP")
    wallet_post(db, pi.user_id, pi.amount, "TOPUP", f"topup:{pi.id}", ref=pi.receipt_no, note="Wallet top-up (sandbox)")
    notify(db, pi.user_id, "payment_ok", f"Wallet top-up of Rs {pi.amount} successful (sandbox). Receipt {pi.receipt_no}.", "/wallet")
    return {"duplicate": False, "status": "SUCCEEDED", "receipt_no": pi.receipt_no}


@router.post("/callback")
def callback(body: CallbackIn, db: Session = Depends(get_db)):
    out = apply_callback(db, body.intent_id, body.status, body.amount, body.signature)
    db.commit()
    return out


@router.post("/sandbox/pay/{intent_id}")
def sandbox_pay(intent_id: int, succeed: bool = True, u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    """Built-in simulator standing in for a gateway: signs and delivers the callback to our own verifier.
    Set SANDBOX_PAYMENTS=0 when a real gateway is connected: this endpoint then disappears."""
    if os.getenv("SANDBOX_PAYMENTS", "1") == "0":
        raise HTTPException(404, "Not found")
    pi = db.get(PaymentIntent, intent_id)
    if not pi or pi.user_id != u.id:
        raise HTTPException(404, "Payment not found")
    status = "SUCCEEDED" if succeed else "FAILED"
    out = apply_callback(db, pi.id, status, pi.amount, sign(pi.id, status, pi.amount))
    db.commit()
    return {**out, "label": LABEL}


@router.get("/receipt/{ref}")
def receipt(ref: str, u: User = Depends(require("buyer")), db: Session = Depends(get_db)):
    pi = db.execute(select(PaymentIntent).where(PaymentIntent.receipt_no == ref, PaymentIntent.user_id == u.id)).scalar_one_or_none()
    if not pi:
        raise HTTPException(404, "Receipt not found")
    return {"receipt_no": pi.receipt_no, "amount": pi.amount, "paid_at": pi.created_at, "buyer": u.name, "label": LABEL}
