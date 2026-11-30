from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator


LANG_CODES = {"en", "as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur"}


def normalize_phone(raw: str) -> str:
    """Accepts '98765 43210', '+91 98765-43210', '09876543210', '919876543210' -> '9876543210'. Raises ValueError if not an Indian mobile."""
    d = "".join(ch for ch in str(raw) if ch.isdigit())
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    if len(d) != 10 or d[0] not in "6789":
        raise ValueError("Enter a valid 10-digit Indian mobile number (it starts with 6, 7, 8 or 9)")
    return d


class OtpRequest(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return normalize_phone(v)


class OtpVerify(BaseModel):
    phone: str
    code: str
    name: str = Field(default="", max_length=100)
    language: str = "en"

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return normalize_phone(v)

    @field_validator("code")
    @classmethod
    def _code(cls, v):
        d = "".join(ch for ch in str(v) if not ch.isspace() and ch != "-")
        if len(d) != 6 or not d.isdigit():
            raise ValueError("The code is 6 digits")
        return d

    @field_validator("language")
    @classmethod
    def _lang(cls, v):
        return v if v in LANG_CODES else "en"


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
