"""Shared helpers: auth, ledgers (wallet, points), notifications, audit, realtime hub."""
import asyncio
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import jwt
from fastapi import Depends, HTTPException, Header, WebSocket
from sqlalchemy import String, select, func
from sqlalchemy.orm import Session

from . import config
from .db import get_db
from .models import (User, WalletEntry, PointsEntry, Notification, AuditLog, Setting, now)


# ---------- passwords / tokens ----------
def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return salt.hex() + ":" + h.hex()


def check_password(pw: str, stored: str | None) -> bool:
    if not stored:
        return False
    salt, h = stored.split(":")
    cand = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1)
    return hmac.compare_digest(cand.hex(), h)


def make_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=config.JWT_HOURS)
    return jwt.encode({"sub": str(user.id), "role": user.role, "exp": exp}, config.JWT_SECRET, algorithm="HS256")


def user_from_token(db: Session, token: str) -> User:
    try:
        data = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    try:
        uid = int(data["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(401, "Invalid or expired token")
    u = db.get(User, uid) if 0 < uid < 2_147_483_647 else None
    if not u:
        raise HTTPException(401, "Unknown user")
    if u.suspended:
        raise HTTPException(403, "Account suspended")
    return u


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Login required")
    return user_from_token(db, authorization[7:])


def require(*roles: str):
    def dep(u: User = Depends(current_user)) -> User:
        if u.role not in roles:
            raise HTTPException(403, f"Requires role: {', '.join(roles)}")
        return u
    return dep


def require_verified_buyer(u: User = Depends(require("buyer"))) -> User:
    if not u.verified:
        raise HTTPException(403, "Buyer not verified by admin yet")
    return u


# ---------- settings ----------
def setting(db: Session, key: str) -> int:
    row = db.get(Setting, key)
    return int(row.value) if row else int(config.POINT_RULES[key])


# ---------- realtime hub (single backend instance) ----------
class Hub:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = {}
        self.loop: asyncio.AbstractEventLoop | None = None  # the server event loop; set at startup

    async def join(self, room: str, ws: WebSocket):
        self.rooms.setdefault(room, set()).add(ws)

    def leave(self, room: str, ws: WebSocket):
        self.rooms.get(room, set()).discard(ws)

    async def publish(self, room: str, payload: dict):
        for ws in list(self.rooms.get(room, ())):
            try:
                await ws.send_json(payload)
            except Exception:
                self.leave(room, ws)


hub = Hub()

def queue_event(db: Session, room: str, payload: dict):
    """Events are held on the session and only broadcast after a successful commit."""
    db.info.setdefault("events", []).append((room, payload))


def flush_events(db: Session):
    """Called from sync (thread-pool) handlers AFTER commit: hands the events to the server event loop thread-safely.
    DB handlers are plain `def` so a request waiting on a row lock never blocks the event loop."""
    items = db.info.pop("events", [])
    if hub.loop is None:
        return
    for room, payload in items:
        asyncio.run_coroutine_threadsafe(hub.publish(room, payload), hub.loop)


from sqlalchemy import event as _sa_event  # noqa: E402


@_sa_event.listens_for(Session, "after_commit")
def _publish_after_commit(session: Session):
    """Every committed transaction publishes its queued realtime events, so no endpoint can forget to."""
    flush_events(session)


# ---------- notifications / audit ----------
def notify(db: Session, user_id: int, kind: str, text: str, link: str = ""):
    n = Notification(user_id=user_id, kind=kind, text=text, link=link)
    db.add(n)
    queue_event(db, f"user:{user_id}", {"type": "notification", "kind": kind, "text": text, "link": link})


def audit(db: Session, actor_id: int | None, action: str, target: str = "", reason: str = ""):
    db.add(AuditLog(actor_id=actor_id, action=action, target=target, reason=reason))


# ---------- wallet ledger (append-only, locks user row) ----------
class WalletError(HTTPException):
    pass


def wallet_balance(db: Session, user_id: int) -> Decimal:
    return db.scalar(select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(WalletEntry.user_id == user_id)) or Decimal(0)


def wallet_post(db: Session, user_id: int, amount: Decimal, kind: str, idem_key: str, ref: str = "", note: str = "") -> WalletEntry | None:
    """Idempotent: a repeated idem_key returns None and changes nothing. Never lets balance go negative."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update())  # serialise per user
    if db.scalar(select(WalletEntry.id).where(WalletEntry.idem_key == idem_key)):
        return None
    bal = wallet_balance(db, user_id)
    if bal + amount < 0:
        raise WalletError(402, f"Insufficient wallet balance (have Rs {bal}, need Rs {-amount})")
    e = WalletEntry(user_id=user_id, amount=amount, kind=kind, ref=ref, idem_key=idem_key,
                    balance_after=bal + amount, note=note)
    db.add(e)
    db.flush()
    if amount < 0 and bal + amount < config.LOW_BALANCE:
        notify(db, user_id, "low_balance", f"Wallet balance is low: Rs {bal + amount}", "/wallet")
    return e


# ---------- points ledger ----------
def points_balance(db: Session, user_id: int) -> dict:
    rows = db.execute(select(PointsEntry.status, func.coalesce(func.sum(PointsEntry.points), 0))
                      .where(PointsEntry.user_id == user_id).group_by(PointsEntry.status)).all()
    d = {s: int(v) for s, v in rows}
    return {"available": d.get("CONFIRMED", 0), "pending": d.get("PENDING", 0)}


def award(db: Session, user_id: int, points: int, kind: str, ref: str, status: str = "CONFIRMED", note: str = "") -> bool:
    """Idempotent through unique (user, kind, ref). Returns True if newly awarded."""
    from sqlalchemy.dialects.postgresql import insert
    stmt = insert(PointsEntry).values(user_id=user_id, points=points, kind=kind, ref=ref, status=status,
                                      note=note, created_at=now()).on_conflict_do_nothing(constraint="uq_points_once").returning(PointsEntry.id)
    return db.execute(stmt).first() is not None     # rowcount is -1 for ON CONFLICT inserts on this driver; RETURNING is exact


def award_daily_capped(db: Session, user_id: int, points: int, kind: str, ref: str, cap: int, note: str = "") -> bool:
    start = now().replace(hour=0, minute=0, second=0, microsecond=0)
    got = db.scalar(select(func.coalesce(func.sum(PointsEntry.points), 0)).where(
        PointsEntry.user_id == user_id, PointsEntry.kind == kind, PointsEntry.created_at >= start,
        PointsEntry.status != "VOID")) or 0
    if got + points > cap:
        return False
    return award(db, user_id, points, kind, ref, note=note)


def new_receipt(prefix: str = "RCPT") -> str:
    return f"{prefix}-{datetime.now().strftime('%y%m%d')}-{secrets.token_hex(3).upper()}"


# ---------- tiny in-memory sliding-window rate limiter (per process; enough for one API instance, a shared store is needed for many) ----------
import threading as _th
import time as _time
from collections import defaultdict as _dd, deque as _dq

_hits: dict = _dd(_dq)
_hits_lock = _th.Lock()


def rate_limit(key: str, limit: int, window_s: int, message: str = "Too many requests. Please slow down."):
    now_ = _time.monotonic()
    with _hits_lock:
        q = _hits[key]
        while q and now_ - q[0] > window_s:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, message, headers={"Retry-After": str(window_s)})
        q.append(now_)
        if len(_hits) > 50_000:                       # keep memory bounded
            for k in [k for k, v in _hits.items() if not v][:10_000]:
                _hits.pop(k, None)


def client_ip(request) -> str:
    return request.client.host if request.client else "unknown"


def capped_pair_points(db: Session, farmer_id: int, buyer_id: int, pts: int, kind: str = "sale") -> int:
    """Wash-trading guard: points a farmer earns from ONE buyer are capped per sale and per rolling 24 hours, so two cooperating accounts cannot farm points."""
    from sqlalchemy import literal
    from .models import Txn
    since = now() - timedelta(hours=24)
    used = db.scalar(select(func.coalesce(func.sum(PointsEntry.points), 0)).join(Txn, PointsEntry.ref == literal("txn:") + func.cast(Txn.id, String)).where(
        PointsEntry.user_id == farmer_id, PointsEntry.kind == kind, PointsEntry.status != "VOID", PointsEntry.created_at >= since, Txn.buyer_id == buyer_id)) or 0
    cap = config.SALE_POINTS_PAIR_DAILY_CAP if kind == "sale" else config.ACCURATE_PAIR_DAILY_MAX * int(setting(db, "accurate"))
    return max(0, min(pts, config.SALE_POINTS_TXN_CAP if kind == "sale" else pts, cap - int(used)))
