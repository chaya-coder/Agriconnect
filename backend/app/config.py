import os
from decimal import Decimal

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres@localhost:5433/agriconnect")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")
JWT_HOURS = 24 * 7
PAYMENT_SECRET = os.getenv("PAYMENT_SECRET", "dev-sandbox-webhook-secret")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")  # optional free-tier key; agent works without it

KG_PER_QUINTAL = Decimal(100)
MIN_INCREMENT = Decimal(os.getenv("MIN_INCREMENT", "5"))  # Rs per quintal
LOW_BALANCE = Decimal("500")
AUCTION_RESET_SECONDS = 60
AUCTION_MAX_EXTENSIONS = 5
ACCEPT_GRACE_HOURS = 24
PAY_WINDOW_HOURS = 24
POINT_RULES = {  # defaults; admin can override through the settings table
    "profile": 50, "listing": 10, "listing_daily_cap": 50,
    "respond": 2, "respond_daily_cap": 10, "accurate": 20,
    "sale_per_rupees": 100, "redeem_cap_pct": 20,
}
