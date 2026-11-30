"""DEMO-ONLY helpers: list the seeded demo personas and switch into one with a single click.
Enabled only when the API is started with ALLOW_DEV_RESET=1 (never in production). Only accounts created by the demo seed
(@agriconnect.demo emails and 90000000xx mobiles) can be used. No password is stored in the browser: the switcher asks the server
for a session token for the chosen demo account."""
import os

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .core import make_token
from .db import get_db
from .models import User

router = APIRouter(prefix="/dev")
DEMO_PASSWORD = "Demo@1234"
ORDER = {"farmer": 0, "buyer": 1, "company": 2, "admin": 3}


def _enabled():
    if os.getenv("ALLOW_DEV_RESET") != "1":
        raise HTTPException(404, "Not found")


def dev_action(x_agriconnect_dev: str = Header(default="")):
    """State-changing demo actions need a custom header: a browser page on another origin cannot send it without a CORS preflight,
    which the API refuses, so a malicious web page cannot reset the database or mint demo tokens (CSRF)."""
    _enabled()
    if x_agriconnect_dev != "1":
        raise HTTPException(403, "Missing X-AgriConnect-Dev header")


def _is_demo(u: User) -> bool:
    return bool((u.email or "").endswith("@agriconnect.demo") or (u.phone or "").startswith("90000000"))


def _subtitle(u: User) -> str:
    if u.role == "farmer":
        return f"{u.district or 'Farmer'} · {', '.join(u.crops or [])}" if u.crops else (u.district or "Farmer")
    if u.role == "buyer":
        return f"{(u.buyer_type or 'buyer').title()} · {u.district or ''}".strip(" ·")
    if u.role == "company":
        return u.company_name or "Company"
    return "Platform administrator"


@router.get("/personas")
def personas(db: Session = Depends(get_db)):
    _enabled()
    rows = [u for u in db.execute(select(User)).scalars() if _is_demo(u)]
    rows.sort(key=lambda u: (ORDER.get(u.role, 9), u.id))
    return {"demo_mode": True, "password": DEMO_PASSWORD, "personas": [
        {"id": u.id, "role": u.role, "name": u.name, "subtitle": _subtitle(u), "language": u.language,
         "login": u.phone if u.role == "farmer" else u.email, "login_kind": "mobile + simulated OTP" if u.role == "farmer" else "email + password",
         "verified": u.verified, "suspended": u.suspended, "note": "Unverified (for the verification demo)" if (not u.verified and u.role != "farmer") else ("Suspended" if u.suspended else "")}
        for u in rows]}


class LoginAs(BaseModel):
    user_id: int


@router.post("/login-as")
def login_as(body: LoginAs, db: Session = Depends(get_db), _=Depends(dev_action)):
    u = db.get(User, body.user_id)
    if not u or not _is_demo(u):
        raise HTTPException(404, "Not a demo account")
    if u.suspended:
        raise HTTPException(403, "This demo account is suspended")
    return {"token": make_token(u), "demo": True}
