import hashlib
import hmac
import json
import os
import secrets
from decimal import Decimal
from pathlib import Path

PRODUCTION = os.getenv("APP_ENV") == "production"
_KNOWN_PUBLIC = ("dev-only-change-me", "dev-sandbox-webhook-secret", "change-me")
_SECRETS_FILE = Path(__file__).resolve().parent.parent / ".dev_secrets.json"


def _secret(env_name: str, key: str) -> str:
    """Fail closed. Production must supply a strong secret; elsewhere a RANDOM secret is generated once and kept in a git-ignored file
    (there is no built-in default, so a published default cannot be used to forge tokens)."""
    v = os.getenv(env_name)
    if v:
        if PRODUCTION and (len(v) < 32 or v.startswith(_KNOWN_PUBLIC)):
            raise RuntimeError(f"{env_name} must be a random string of at least 32 characters when APP_ENV=production")
        return v
    if PRODUCTION:
        raise RuntimeError(f"Set {env_name} (random, at least 32 characters) when APP_ENV=production")
    store = json.loads(_SECRETS_FILE.read_text(encoding="utf-8")) if _SECRETS_FILE.exists() else {}
    if key not in store:
        store[key] = secrets.token_urlsafe(48)
        _SECRETS_FILE.write_text(json.dumps(store), encoding="utf-8")
    return store[key]

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres@localhost:5433/agriconnect")
JWT_SECRET = _secret("JWT_SECRET", "jwt")
JWT_HOURS = 24 * 7
PAYMENT_SECRET = _secret("PAYMENT_SECRET", "payment")


def derive(purpose: str) -> str:
    """Separate keys for separate jobs (OTP hashing, agent action tokens) derived from the JWT secret, so one leak of a purpose does not become a JWT."""
    return hmac.new(JWT_SECRET.encode(), f"agriconnect:{purpose}".encode(), hashlib.sha256).hexdigest()

LLM_API_KEY = os.getenv("LLM_API_KEY", "")  # optional free-tier key; agent works without it

KG_PER_QUINTAL = Decimal(100)
MIN_INCREMENT = Decimal(os.getenv("MIN_INCREMENT", "5"))  # Rs per quintal
LOW_BALANCE = Decimal("500")
AUCTION_RESET_SECONDS = 60
AUCTION_MAX_EXTENSIONS = 5
ACCEPT_GRACE_HOURS = 24
PAY_WINDOW_HOURS = 24
SALE_POINTS_TXN_CAP = 500            # anti wash-trading: most points one sale can earn
SALE_POINTS_PAIR_DAILY_CAP = 1000   # ... and most points one buyer-farmer pair can generate in 24 hours
ACCURATE_PAIR_DAILY_MAX = 2
POINT_RULES = {  # defaults; admin can override through the settings table
    "profile": 50, "listing": 10, "listing_daily_cap": 50,
    "respond": 2, "respond_daily_cap": 10, "accurate": 20,
    "sale_per_rupees": 100, "redeem_cap_pct": 20,
}
