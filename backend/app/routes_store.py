"""Rewards, equipment marketplace, company interface."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import config
from .core import (current_user, require, points_balance, setting, award, wallet_post, notify, hash_password, make_token, audit)
from .db import get_db
from .models import User, Product, Offer, Order, PointsEntry, now
from .routes_core import user_dict

router = APIRouter()
Q = Decimal("0.01")
LOYALTY_NOTE = "Reward points are platform loyalty credits - not cash, not a loan, not withdrawable."


# ---------------- rewards ----------------
@router.get("/rewards")
def rewards(u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    rows = db.execute(select(PointsEntry).where(PointsEntry.user_id == u.id).order_by(PointsEntry.id.desc()).limit(100)).scalars()
    rules = [
        {"action": "Complete your profile", "points": setting(db, "profile"), "note": "once"},
        {"action": "List produce", "points": setting(db, "listing"), "note": f"daily cap {setting(db, 'listing_daily_cap')}"},
        {"action": "Respond to a bid (accept or reject)", "points": setting(db, "respond"), "note": f"daily cap {setting(db, 'respond_daily_cap')}"},
        {"action": "Buyer confirms produce 'as described'", "points": setting(db, "accurate"), "note": "per sale"},
        {"action": "Completed sale", "points": f"1 per Rs {setting(db, 'sale_per_rupees')}", "note": "pending until delivery confirmed"},
    ]
    return {"balance": points_balance(db, u.id), "note": LOYALTY_NOTE, "rules": rules,
            "value": f"1 point = Rs 1 discount, up to {setting(db, 'redeem_cap_pct')}% of an order",
            "history": [{"id": p.id, "points": p.points, "kind": p.kind, "status": p.status, "note": p.note, "created_at": p.created_at} for p in rows]}


# ---------------- catalogue ----------------
def product_dict(p: Product, db: Session, farmer: bool = False) -> dict:
    offer = best_offer(db, p.id)
    d = {"id": p.id, "category": p.category, "name": p.name, "description": p.description, "price": p.price,
         "crops": p.crops, "specs": p.specs, "stock": p.stock, "company": p.company.company_name or p.company.name if p.company else "AgriConnect",
         "farmer_discount_pct": p.farmer_discount_pct,
         "offer": {"id": offer.id, "title": offer.title, "discount_pct": offer.discount_pct, "valid_until": offer.valid_until} if offer else None}
    return d


def best_offer(db: Session, product_id: int) -> Offer | None:
    return db.execute(select(Offer).where(Offer.product_id == product_id, Offer.active.is_(True),
                                          (Offer.valid_until.is_(None)) | (Offer.valid_until > now()))
                      .order_by(Offer.discount_pct.desc()).limit(1)).scalar_one_or_none()


@router.get("/store/products")
def products(category: str | None = None, q: str | None = None, crop: str | None = None, db: Session = Depends(get_db)):
    st = select(Product).where(Product.active.is_(True))
    if category:
        st = st.where(Product.category == category)
    if q:
        st = st.where(func.lower(Product.name).like(f"%{q.lower()}%"))
    rows = [product_dict(p, db) for p in db.execute(st.order_by(Product.id)).scalars()]
    if crop:
        rows = [r for r in rows if crop.lower() in [c.lower() for c in r["crops"]]]
    return rows


@router.get("/store/compare")
def compare(ids: str = Query(...), db: Session = Depends(get_db)):
    try:
        idl = [int(i) for i in ids.split(",") if i][:4]
    except ValueError:
        raise HTTPException(422, "ids must be comma-separated integers")
    if not 2 <= len(idl) <= 3:
        raise HTTPException(422, "Compare 2 or 3 products")
    ps = [db.get(Product, i) for i in idl]
    if any(p is None for p in ps):
        raise HTTPException(404, "Product not found")
    items = [product_dict(p, db) for p in ps]
    keys = sorted({k for i in items for k in i["specs"]})
    return {"items": items, "spec_keys": keys}


@router.get("/store/recommend")
def recommend(u: User = Depends(require("farmer")), db: Session = Depends(get_db)):
    crops = {c.lower() for c in (u.crops or [])}
    out = []
    for p in db.execute(select(Product).where(Product.active.is_(True))).scalars():
        match = sorted(crops & {c.lower() for c in p.crops})
        if match:
            d = product_dict(p, db)
            d["why"] = f"Suits your crop(s): {', '.join(match)}"
            out.append(d)
    return {"basis": "Matched on crops in your profile (rule-based, not AI-predicted)", "items": out}


# ---------------- ordering ----------------
class OrderIn(BaseModel):
    product_id: int
    qty: int = Field(default=1, ge=1, le=100)
    use_points: int = Field(default=0, ge=0)
    payment: str = Field(default="COD", pattern="^(WALLET|COD)$")
    address: str = Field(default="", max_length=300)


def quote(db: Session, u: User, product_id: int, qty: int, use_points: int) -> dict:
    p = db.get(Product, product_id)
    if not p or not p.active:
        raise HTTPException(404, "Product not found")
    gross = (p.price * qty).quantize(Q)
    fdisc = (gross * p.farmer_discount_pct / 100).quantize(Q) if u.role == "farmer" else Decimal(0)
    offer = best_offer(db, p.id)
    odisc = (gross * offer.discount_pct / 100).quantize(Q) if offer else Decimal(0)
    after = gross - fdisc - odisc
    cap = int(after * setting(db, "redeem_cap_pct") / 100)
    avail = points_balance(db, u.id)["available"] if u.role == "farmer" else 0
    pts = min(use_points, cap, avail)
    return {"product": product_dict(p, db), "qty": qty, "list_total": gross, "farmer_discount": fdisc, "offer_discount": odisc,
            "offer_id": offer.id if offer else None, "points_used": pts, "points_cap": cap, "points_available": avail,
            "total": after - Decimal(pts), "note": LOYALTY_NOTE}


@router.get("/store/quote")
def get_quote(product_id: int, qty: int = 1, use_points: int = 0, u: User = Depends(require("farmer", "buyer")), db: Session = Depends(get_db)):
    return quote(db, u, product_id, qty, use_points)


@router.post("/store/orders")
def place_order(body: OrderIn, u: User = Depends(require("farmer", "buyer")), db: Session = Depends(get_db)):
    if body.payment == "WALLET" and u.role != "buyer":
        raise HTTPException(422, "Wallet is for buyers only; farmers pay on delivery")
    p = db.execute(select(Product).where(Product.id == body.product_id).with_for_update()).scalar_one_or_none()
    if not p or not p.active:
        raise HTTPException(404, "Product not found")
    if p.stock < body.qty:
        raise HTTPException(409, "Not enough stock")
    qt = quote(db, u, body.product_id, body.qty, body.use_points)
    if body.use_points and u.role == "farmer" and qt["points_used"] != body.use_points:
        raise HTTPException(422, f"You can use at most {qt['points_used']} points here (cap {qt['points_cap']}, balance {qt['points_available']})")
    o = Order(user_id=u.id, product_id=p.id, offer_id=qt["offer_id"], qty=body.qty, list_total=qt["list_total"],
              farmer_discount=qt["farmer_discount"], offer_discount=qt["offer_discount"], points_used=qt["points_used"],
              total=qt["total"], payment=body.payment, address=body.address)
    db.add(o)
    db.flush()
    p.stock -= body.qty
    if qt["points_used"]:
        db.execute(select(User.id).where(User.id == u.id).with_for_update())  # serialise points spend
        if points_balance(db, u.id)["available"] < qt["points_used"]:
            raise HTTPException(409, "Not enough points")
        db.add(PointsEntry(user_id=u.id, points=-qt["points_used"], kind="redeem", ref=f"order:{o.id}", status="CONFIRMED", note=f"Redeemed on order #{o.id}"))
    if body.payment == "WALLET":
        wallet_post(db, u.id, -o.total, "PAY_ORDER", f"order:{o.id}", ref=f"order:{o.id}", note=f"Order #{o.id}")
    if p.company_id:
        notify(db, p.company_id, "order", f"New order #{o.id}: {p.name} x{o.qty}", "/company")
    db.commit()
    return order_dict(o)


def order_dict(o: Order) -> dict:
    return {"id": o.id, "product": o.product.name, "category": o.product.category, "qty": o.qty, "list_total": o.list_total,
            "farmer_discount": o.farmer_discount, "offer_discount": o.offer_discount, "points_used": o.points_used,
            "total": o.total, "payment": o.payment, "status": o.status, "address": o.address, "created_at": o.created_at,
            "tracking": ["PLACED", "PACKED", "SHIPPED", "DELIVERED"]}


@router.get("/store/orders")
def my_orders(u: User = Depends(require("farmer", "buyer")), db: Session = Depends(get_db)):
    return [order_dict(o) for o in db.execute(select(Order).where(Order.user_id == u.id).order_by(Order.id.desc())).scalars()]


@router.post("/store/orders/{oid}/cancel")
def cancel_order(oid: int, u: User = Depends(require("farmer", "buyer")), db: Session = Depends(get_db)):
    o = db.execute(select(Order).where(Order.id == oid).with_for_update()).scalar_one_or_none()
    if not o or o.user_id != u.id:
        raise HTTPException(404, "Order not found")
    if o.status != "PLACED":
        raise HTTPException(409, f"Cannot cancel a {o.status} order")
    o.status = "CANCELLED"
    o.product.stock += o.qty
    if o.payment == "WALLET":
        wallet_post(db, u.id, o.total, "REFUND", f"orderrefund:{o.id}", ref=f"order:{o.id}", note=f"Refund order #{o.id}")
    if o.points_used:
        db.add(PointsEntry(user_id=u.id, points=o.points_used, kind="redeem_refund", ref=f"order:{o.id}", note=f"Points returned for order #{o.id}"))
    db.commit()
    return order_dict(o)


# ---------------- company interface ----------------
class CompanyRegister(BaseModel):
    name: str = Field(min_length=2)
    company_name: str = Field(min_length=2)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)


@router.post("/auth/company/register")
def company_register(body: CompanyRegister, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.email == body.email.lower())):
        raise HTTPException(409, "Email already registered")
    u = User(role="company", email=body.email.lower(), password_hash=hash_password(body.password), name=body.name,
             company_name=body.company_name, verified=False)
    db.add(u)
    db.commit()
    return {"token": make_token(u), "user": user_dict(u), "notice": "Registered. An admin must verify your company before products go live."}


class ProductIn(BaseModel):
    category: str = Field(pattern="^(equipment|seed|fertilizer|tool)$")
    name: str = Field(min_length=2, max_length=120)
    description: str = ""
    price: Decimal = Field(gt=0)
    farmer_discount_pct: Decimal = Field(default=0, ge=0, le=90)
    crops: list[str] = []
    specs: dict = {}
    stock: int = Field(default=100, ge=0)


class OfferIn(BaseModel):
    product_id: int
    title: str = Field(min_length=3, max_length=120)
    discount_pct: Decimal = Field(gt=0, le=90)
    days_valid: int | None = Field(default=30, ge=1, le=365)


def verified_company(u: User = Depends(require("company"))):
    if not u.verified:
        raise HTTPException(403, "Company not verified by admin yet")
    return u


@router.get("/company/dashboard")
def company_dash(u: User = Depends(require("company")), db: Session = Depends(get_db)):
    prods = db.execute(select(Product).where(Product.company_id == u.id)).scalars().all()
    ids = [p.id for p in prods]
    offers = db.execute(select(Offer).where(Offer.company_id == u.id)).scalars().all()
    orders = db.execute(select(Order).where(Order.product_id.in_(ids)).order_by(Order.id.desc())).scalars().all() if ids else []
    redemptions = [o for o in orders if o.points_used > 0]
    return {"verified": u.verified, "products": [product_dict(p, db) for p in prods],
            "offers": [{"id": o.id, "title": o.title, "product": o.product.name, "discount_pct": o.discount_pct, "active": o.active, "valid_until": o.valid_until} for o in offers],
            "orders": [order_dict(o) | {"order_user": o.user_id} for o in orders],
            "redemptions": {"count": len(redemptions), "points": sum(o.points_used for o in redemptions)}}


@router.post("/company/products")
def add_product(body: ProductIn, u: User = Depends(verified_company), db: Session = Depends(get_db)):
    p = Product(company_id=u.id, **body.model_dump())
    db.add(p)
    db.commit()
    return product_dict(p, db)


@router.post("/company/offers")
def add_offer(body: OfferIn, u: User = Depends(verified_company), db: Session = Depends(get_db)):
    from datetime import timedelta
    p = db.get(Product, body.product_id)
    if not p or p.company_id != u.id:
        raise HTTPException(404, "Product not found")
    o = Offer(company_id=u.id, product_id=p.id, title=body.title, discount_pct=body.discount_pct,
              valid_until=now() + timedelta(days=body.days_valid) if body.days_valid else None)
    db.add(o)
    db.commit()
    return {"id": o.id, "title": o.title, "discount_pct": o.discount_pct}


@router.post("/company/offers/{oid}/toggle")
def toggle_offer(oid: int, u: User = Depends(verified_company), db: Session = Depends(get_db)):
    o = db.get(Offer, oid)
    if not o or o.company_id != u.id:
        raise HTTPException(404, "Offer not found")
    o.active = not o.active
    db.commit()
    return {"id": o.id, "active": o.active}


@router.post("/company/orders/{oid}/status")
def set_order_status(oid: int, status: str, u: User = Depends(verified_company), db: Session = Depends(get_db)):
    flow = ["PLACED", "PACKED", "SHIPPED", "DELIVERED"]
    o = db.get(Order, oid)
    if not o or o.product.company_id != u.id:
        raise HTTPException(404, "Order not found")
    if status not in flow or o.status not in flow or flow.index(status) != flow.index(o.status) + 1:
        raise HTTPException(409, f"Order is {o.status}; next allowed: {flow[flow.index(o.status) + 1] if o.status in flow and o.status != 'DELIVERED' else 'none'}")
    o.status = status
    notify(db, o.user_id, "order_status", f"Your order #{o.id} is now {status}.", "/store/orders")
    db.commit()
    return order_dict(o)
