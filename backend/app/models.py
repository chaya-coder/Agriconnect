from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (String, Integer, Numeric, Boolean, DateTime, ForeignKey, Text, JSON,
                        UniqueConstraint, Index, CheckConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now():
    return datetime.now(timezone.utc)


Money = Numeric(14, 2)
TS = DateTime(timezone=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(12))  # farmer buyer company admin
    phone: Mapped[str | None] = mapped_column(String(15), unique=True)
    email: Mapped[str | None] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(100), default="")
    buyer_type: Mapped[str | None] = mapped_column(String(20))  # retailer wholesaler company consumer
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    suspended: Mapped[bool] = mapped_column(Boolean, default=False)
    language: Mapped[str] = mapped_column(String(8), default="en")
    state: Mapped[str] = mapped_column(String(60), default="")
    district: Mapped[str] = mapped_column(String(60), default="")
    lat: Mapped[float | None] = mapped_column(Numeric(9, 6))
    lon: Mapped[float | None] = mapped_column(Numeric(9, 6))
    crops: Mapped[list] = mapped_column(JSON, default=list)
    farm_acres: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    farming_details: Mapped[str] = mapped_column(Text, default="")
    profile_complete: Mapped[bool] = mapped_column(Boolean, default=False)
    company_name: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class Otp(Base):
    __tablename__ = "otps"
    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(15), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(TS)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Listing(Base):
    __tablename__ = "listings"
    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    crop: Mapped[str] = mapped_column(String(60), index=True)
    variety: Mapped[str] = mapped_column(String(60), default="")
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    quality: Mapped[str] = mapped_column(String(20), default="B")  # farmer-declared grade A/B/C
    harvest_date: Mapped[datetime | None] = mapped_column(TS)
    expected_price: Mapped[Decimal] = mapped_column(Money)  # per quintal
    min_price: Mapped[Decimal] = mapped_column(Money)
    state: Mapped[str] = mapped_column(String(60), default="")
    district: Mapped[str] = mapped_column(String(60), default="")
    lat: Mapped[float | None] = mapped_column(Numeric(9, 6))
    lon: Mapped[float | None] = mapped_column(Numeric(9, 6))
    images: Mapped[list] = mapped_column(JSON, default=list)
    pool_id: Mapped[int | None] = mapped_column(ForeignKey("pools.id"), index=True)   # KrishiPool lot
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="DRAFT", index=True)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    starts_at: Mapped[datetime | None] = mapped_column(TS)
    ends_at: Mapped[datetime | None] = mapped_column(TS)
    extensions: Mapped[int] = mapped_column(Integer, default=0)
    cancel_reason: Mapped[str | None] = mapped_column(Text)
    parent_listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id"))
    event_seq: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    farmer: Mapped[User] = relationship(foreign_keys=[farmer_id])
    __table_args__ = (CheckConstraint("quantity_kg > 0"), CheckConstraint("min_price > 0"))


class Bid(Base):
    __tablename__ = "bids"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    term: Mapped[str] = mapped_column(String(10))  # PICKUP | DELIVER
    price: Mapped[Decimal] = mapped_column(Money)  # per quintal
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    revision: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(12), default="ACTIVE")  # ACTIVE SUPERSEDED REJECTED ACCEPTED VOIDED
    note: Mapped[str] = mapped_column(String(300), default="")
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    buyer: Mapped[User] = relationship(foreign_keys=[buyer_id])
    __table_args__ = (
        Index("one_active_bid_per_buyer_listing_term", "listing_id", "buyer_id", "term",
              unique=True, postgresql_where=text("status = 'ACTIVE'")),
        Index("one_accepted_bid_per_listing", "listing_id", unique=True,
              postgresql_where=text("status = 'ACCEPTED'")),
        CheckConstraint("quantity_kg > 0"), CheckConstraint("price > 0"),
    )


class Txn(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), unique=True)
    bid_id: Mapped[int] = mapped_column(ForeignKey("bids.id"), unique=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    price: Mapped[Decimal] = mapped_column(Money)
    amount: Mapped[Decimal] = mapped_column(Money)
    term: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(16), default="PENDING_PAYMENT", index=True)
    accurate_confirmed: Mapped[bool | None] = mapped_column(Boolean)
    cancel_reason: Mapped[str | None] = mapped_column(Text)
    receipt_no: Mapped[str | None] = mapped_column(String(30))
    expires_at: Mapped[datetime] = mapped_column(TS)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    paid_at: Mapped[datetime | None] = mapped_column(TS)
    dispatched_at: Mapped[datetime | None] = mapped_column(TS)
    completed_at: Mapped[datetime | None] = mapped_column(TS)
    listing: Mapped[Listing] = relationship()
    buyer: Mapped[User] = relationship(foreign_keys=[buyer_id])
    farmer: Mapped[User] = relationship(foreign_keys=[farmer_id])


class WalletEntry(Base):  # append-only ledger
    __tablename__ = "wallet_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    amount: Mapped[Decimal] = mapped_column(Money)  # signed
    kind: Mapped[str] = mapped_column(String(20))  # TOPUP PAY_BID REFUND PAY_ORDER
    ref: Mapped[str] = mapped_column(String(40), default="")
    idem_key: Mapped[str] = mapped_column(String(80), unique=True)
    balance_after: Mapped[Decimal] = mapped_column(Money)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class PaymentIntent(Base):
    __tablename__ = "payment_intents"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    amount: Mapped[Decimal] = mapped_column(Money)
    status: Mapped[str] = mapped_column(String(12), default="CREATED")  # CREATED SUCCEEDED FAILED
    provider: Mapped[str] = mapped_column(String(20), default="simulator")
    receipt_no: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class PointsEntry(Base):  # append-only ledger (status moves PENDING -> CONFIRMED/VOID)
    __tablename__ = "points_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    points: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(10), default="CONFIRMED")
    ref: Mapped[str] = mapped_column(String(40), default="")
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    __table_args__ = (UniqueConstraint("user_id", "kind", "ref", name="uq_points_once"),)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(24))
    text: Mapped[str] = mapped_column(String(300))
    link: Mapped[str] = mapped_column(String(120), default="")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(40))
    target: Mapped[str] = mapped_column(String(60), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(String(100))


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    category: Mapped[str] = mapped_column(String(20))  # equipment seed fertilizer tool
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[Decimal] = mapped_column(Money)
    farmer_discount_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    crops: Mapped[list] = mapped_column(JSON, default=list)
    specs: Mapped[dict] = mapped_column(JSON, default=dict)
    stock: Mapped[int] = mapped_column(Integer, default=100)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    company: Mapped[User | None] = relationship(foreign_keys=[company_id])


class Offer(Base):  # company-sponsored
    __tablename__ = "offers"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    title: Mapped[str] = mapped_column(String(120))
    discount_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    valid_until: Mapped[datetime | None] = mapped_column(TS)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    product: Mapped[Product] = relationship()


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    offer_id: Mapped[int | None] = mapped_column(ForeignKey("offers.id"))
    qty: Mapped[int] = mapped_column(Integer, default=1)
    list_total: Mapped[Decimal] = mapped_column(Money)
    farmer_discount: Mapped[Decimal] = mapped_column(Money, default=0)
    offer_discount: Mapped[Decimal] = mapped_column(Money, default=0)
    points_used: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[Decimal] = mapped_column(Money)
    payment: Mapped[str] = mapped_column(String(10))  # WALLET COD
    status: Mapped[str] = mapped_column(String(12), default="PLACED")  # PLACED PACKED SHIPPED DELIVERED CANCELLED
    address: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    product: Mapped[Product] = relationship()


class MarketPrice(Base):
    __tablename__ = "market_prices"
    id: Mapped[int] = mapped_column(primary_key=True)
    crop: Mapped[str] = mapped_column(String(60), index=True)
    market: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(60))
    date: Mapped[datetime] = mapped_column(TS, index=True)
    modal_price: Mapped[Decimal] = mapped_column(Money)  # Rs/quintal
    min_price: Mapped[Decimal | None] = mapped_column(Money)
    max_price: Mapped[Decimal | None] = mapped_column(Money)
    arrivals_qtl: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    source: Mapped[str] = mapped_column(String(80))
    lat: Mapped[float | None] = mapped_column(Numeric(9, 6))
    lon: Mapped[float | None] = mapped_column(Numeric(9, 6))


class Pool(Base):
    """KrishiPool: nearby farmers pool lots of the same crop into one truckload lot (listed under the lead farmer)."""
    __tablename__ = "pools"
    id: Mapped[int] = mapped_column(primary_key=True)
    crop: Mapped[str] = mapped_column(String(60), index=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="OPEN")   # OPEN LISTED CANCELLED
    lat: Mapped[float | None] = mapped_column(Numeric(9, 6))
    lon: Mapped[float | None] = mapped_column(Numeric(9, 6))
    harvest_date: Mapped[datetime | None] = mapped_column(TS)
    listing_id: Mapped[int | None] = mapped_column(Integer)           # set when listed (the Listing points back via pool_id)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    members: Mapped[list["PoolMember"]] = relationship(back_populates="pool", order_by="PoolMember.id")


class PoolMember(Base):
    __tablename__ = "pool_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    pool_id: Mapped[int] = mapped_column(ForeignKey("pools.id"), index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    quality: Mapped[str] = mapped_column(String(1), default="B")
    min_price: Mapped[Decimal] = mapped_column(Money)
    joined_at: Mapped[datetime] = mapped_column(TS, default=now)
    pool: Mapped[Pool] = relationship(back_populates="members")
    farmer: Mapped[User] = relationship()
    __table_args__ = (UniqueConstraint("pool_id", "farmer_id", name="uq_pool_member"), CheckConstraint("quantity_kg > 0", name="ck_pool_qty"))
