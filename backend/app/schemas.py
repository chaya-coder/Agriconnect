from datetime import datetime
from decimal import Decimal
from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints, field_validator


Price = Annotated[Decimal, Field(gt=0, le=1_000_000, max_digits=14, decimal_places=2)]       # Rs per quintal
Kg = Annotated[Decimal, Field(ge=1, le=10_000_000, max_digits=12, decimal_places=2)]
Short = Annotated[str, StringConstraints(max_length=100)]
WEAK_PASSWORDS = {"12345678", "123456789", "password", "password1", "qwerty123", "11111111", "abcd1234", "iloveyou", "admin123", "welcome1"}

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
    phone: str | None = Field(default=None, max_length=15)       # accepted for compatibility but NOT stored (an unverified number must never block a farmer's sign-up)
    state: str = Field(default="", max_length=60)
    district: str = Field(default="", max_length=60)
    language: str = "en"
    company_name: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if len(v) > 120 or v.endswith("@agriconnect.demo"):
            raise ValueError("Please use a different email address")
        return v

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        if v.lower() in WEAK_PASSWORDS or not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Choose a stronger password: at least 8 characters with letters and digits, not a common password")
        return v


class Login(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(max_length=100)


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    language: str | None = Field(default=None, max_length=8)
    state: str | None = Field(default=None, max_length=60)
    district: str | None = Field(default=None, max_length=60)
    lat: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    lon: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    crops: list[Short] | None = Field(default=None, max_length=20)
    farm_acres: Decimal | None = Field(default=None, ge=0, le=100_000, max_digits=10, decimal_places=2)
    farming_details: str | None = Field(default=None, max_length=1000)


class ListingIn(BaseModel):
    crop: str = Field(min_length=2, max_length=60, pattern=r"^[^<>&`{}]+$")
    variety: str = Field(default="", max_length=60, pattern=r"^[^<>&`{}]*$")
    quantity_kg: Kg
    quality: str = Field(default="B", pattern="^[ABC]$")
    harvest_date: datetime | None = None
    expected_price: Price
    min_price: Price
    state: str = Field(default="", max_length=60)
    district: str = Field(default="", max_length=60)
    lat: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    lon: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    images: list[Annotated[str, StringConstraints(max_length=300)]] = Field(default=[], max_length=6)
    description: str = Field(default="", max_length=1000)
    publish: bool = True
    duration_minutes: int = Field(default=60, ge=1, le=7 * 24 * 60)


class BidIn(BaseModel):
    term: str = Field(pattern="^(PICKUP|DELIVER)$")
    price: Price
    quantity_kg: Kg
    note: str = Field(default="", max_length=300)


class ReasonIn(BaseModel):
    reason: str = Field(default="", max_length=300)


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    buyer_id: int | None = None  # farmer must say which buyer thread


class TopupIn(BaseModel):
    amount: Decimal = Field(gt=0, le=100_000, max_digits=14, decimal_places=2)    # sandbox limit per top-up


class CallbackIn(BaseModel):
    intent_id: int = Field(ge=1, le=2_147_483_647)
    status: str = Field(max_length=20)
    amount: Decimal = Field(gt=0, le=500_000, max_digits=14, decimal_places=2)
    signature: str = Field(max_length=128)


class CompleteIn(BaseModel):
    as_described: bool = True
