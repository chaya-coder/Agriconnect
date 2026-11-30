from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class OtpRequest(BaseModel):
    phone: str = Field(pattern=r"^[6-9]\d{9}$")


class OtpVerify(BaseModel):
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    code: str = Field(min_length=6, max_length=6)
    name: str = ""
    language: str = "en"


class BuyerRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=100)
    buyer_type: str = Field(pattern="^(retailer|wholesaler|company|consumer)$")
    phone: str | None = None
    state: str = ""
    district: str = ""
    language: str = "en"
    company_name: str | None = None


class Login(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    name: str | None = None
    language: str | None = None
    state: str | None = None
    district: str | None = None
    lat: float | None = None
    lon: float | None = None
    crops: list[str] | None = None
    farm_acres: Decimal | None = None
    farming_details: str | None = None


class ListingIn(BaseModel):
    crop: str = Field(min_length=2, max_length=60)
    variety: str = ""
    quantity_kg: Decimal = Field(gt=0, le=10_000_000)
    quality: str = Field(default="B", pattern="^[ABC]$")
    harvest_date: datetime | None = None
    expected_price: Decimal = Field(gt=0)
    min_price: Decimal = Field(gt=0)
    state: str = ""
    district: str = ""
    lat: float | None = None
    lon: float | None = None
    images: list[str] = []
    description: str = Field(default="", max_length=1000)
    publish: bool = True
    duration_minutes: int = Field(default=60, ge=1, le=7 * 24 * 60)


class BidIn(BaseModel):
    term: str = Field(pattern="^(PICKUP|DELIVER)$")
    price: Decimal = Field(gt=0)
    quantity_kg: Decimal = Field(gt=0)
    note: str = Field(default="", max_length=300)


class ReasonIn(BaseModel):
    reason: str = Field(default="", max_length=300)


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    buyer_id: int | None = None  # farmer must say which buyer thread


class TopupIn(BaseModel):
    amount: Decimal = Field(gt=0, le=500_000)


class CallbackIn(BaseModel):
    intent_id: int
    status: str
    amount: Decimal
    signature: str


class CompleteIn(BaseModel):
    as_described: bool = True
