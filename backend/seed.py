"""One-command reset + demo seed:  python seed.py [--minimal]   (all data is DEMO data and labelled as such).
Accounts (password for non-farmers: Demo@1234; farmers use OTP, demo farmer phone 9000000001):
  admin@agriconnect.demo | company: agrotech@agriconnect.demo | buyers: buyer1/2/3@agriconnect.demo"""
import sys
from datetime import timedelta
from decimal import Decimal

from app.db import Base, engine, SessionLocal
from app import models as m
from app.core import hash_password, award
from app.marketdata import seed_synthetic
from app.models import now

PW = hash_password("Demo@1234")


def run(inplace: bool = False, demo: bool = True):
    """inplace=True truncates instead of dropping, so it is safe while the API server is running (used by the E2E reset)."""
    if inplace:
        from sqlalchemy import text
        names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
        with engine.begin() as c:
            c.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    else:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    with SessionLocal() as db:
        def user(**kw):
            u = m.User(**kw)
            db.add(u)
            db.flush()
            return u
        admin = user(role="admin", email="admin@agriconnect.demo", password_hash=PW, name="Platform Admin", verified=True)
        company = user(role="company", email="agrotech@agriconnect.demo", password_hash=PW, name="AgroTech Rep", company_name="AgroTech Seeds & Tools", verified=True)
        user(role="company", email="newco@agriconnect.demo", password_hash=PW, name="NewCo Rep", company_name="NewCo Fertilizers", verified=False)
        # Buyers: coordinates are real city centres (OpenStreetMap); distances to the farmer are straight-line estimates.
        b1 = user(role="buyer", email="buyer1@agriconnect.demo", password_hash=PW, name="Bengaluru Fresh Mart", buyer_type="retailer", verified=True, state="Karnataka", district="Bengaluru", lat=12.9716, lon=77.5946)
        b2 = user(role="buyer", email="buyer2@agriconnect.demo", password_hash=PW, name="Davangere Wholesale Traders", buyer_type="wholesaler", verified=True, state="Karnataka", district="Davangere", lat=14.4644, lon=75.9218)
        b3 = user(role="buyer", email="buyer3@agriconnect.demo", password_hash=PW, name="Nashik AgroFoods Ltd", buyer_type="company", verified=True, state="Maharashtra", district="Nashik", lat=19.9975, lon=73.7898)
        user(role="buyer", email="buyer4@agriconnect.demo", password_hash=PW, name="Pending Buyer (unverified)", buyer_type="consumer", verified=False)
        farmer = user(role="farmer", phone="9000000001", name="Ravi Gowda", language="kn", state="Karnataka", district="Shivamogga", lat=13.9299, lon=75.5681,
                      crops=["Tomato", "Rice"], farm_acres=Decimal("4.5"), farming_details="Drip irrigation, 2 seasons/year", profile_complete=True, verified=True)
        award(db, farmer.id, 50, "profile", "profile", note="Profile completed (demo seed)")

        def prod(cat, name, price, fd, crops, specs, desc="", co=company):
            p = m.Product(company_id=co.id, category=cat, name=name, price=Decimal(price), farmer_discount_pct=Decimal(fd), crops=crops, specs=specs, description=desc)
            db.add(p)
            db.flush()
            return p
        p1 = prod("seed", "Hybrid Tomato Seeds (10 g)", 450, 5, ["Tomato"], {"yield": "55 t/acre", "maturity": "70 days", "pack": "10 g"})
        p2 = prod("seed", "Premium Paddy Seeds (5 kg)", 380, 5, ["Rice"], {"yield": "28 qtl/acre", "maturity": "120 days", "pack": "5 kg"})
        p3 = prod("fertilizer", "NPK 19:19:19 (25 kg)", 1450, 6, ["Tomato", "Onion", "Cotton"], {"nutrients": "19-19-19", "pack": "25 kg"})
        p4 = prod("fertilizer", "Urea (45 kg)", 270, 3, ["Rice", "Wheat", "Sugarcane"], {"nutrients": "46% N", "pack": "45 kg"})
        p5 = prod("tool", "Battery Knapsack Sprayer 16 L", 3200, 8, ["Tomato", "Cotton", "Rice"], {"capacity": "16 L", "battery": "12 V", "warranty": "1 year"})
        p6 = prod("tool", "Manual Knapsack Sprayer 16 L", 1400, 5, ["Tomato", "Cotton", "Rice"], {"capacity": "16 L", "battery": "none", "warranty": "6 months"})
        p7 = prod("equipment", "Mini Power Tiller 7 HP", 58000, 4, ["Rice", "Wheat", "Tomato", "Onion"], {"power": "7 HP", "weight": "98 kg", "warranty": "2 years"})
        p8 = prod("equipment", "Drip Irrigation Kit (1 acre)", 21500, 7, ["Tomato", "Onion", "Sugarcane", "Cotton"], {"coverage": "1 acre", "warranty": "3 years", "pack": "Full kit"})
        prod("equipment", "Solar Water Pump 2 HP", 94000, 6, ["Rice", "Sugarcane", "Wheat"], {"power": "2 HP", "warranty": "5 years", "coverage": "up to 3 acres"})
        db.add_all([
            m.Offer(company_id=company.id, product_id=p1.id, title="Kharif seed festival: 15% off hybrid tomato seeds", discount_pct=Decimal(15), valid_until=now() + timedelta(days=60)),
            m.Offer(company_id=company.id, product_id=p5.id, title="Sprayer launch offer", discount_pct=Decimal(10), valid_until=now() + timedelta(days=45)),
            m.Offer(company_id=company.id, product_id=p8.id, title="Drip kit bonus discount", discount_pct=Decimal(5), valid_until=now() + timedelta(days=30)),
        ])
        # an older SOLD listing for history/price analysis
        old = m.Listing(farmer_id=farmer.id, crop="Rice", quantity_kg=Decimal(2000), quality="A", expected_price=Decimal(2600), min_price=Decimal(2300),
                        state="Karnataka", district="Shivamogga", lat=13.9299, lon=75.5681, status="UNSOLD", starts_at=now() - timedelta(days=9), ends_at=now() - timedelta(days=8), description="Demo history lot")
        db.add(old)
        seed_synthetic(db)
        if demo:
            import demo_data
            print("Rich demo data:", demo_data.populate(db))
        db.commit()
    print("Seeded. Demo farmer phone 9000000001 (OTP shown on screen, simulated). Others: password Demo@1234")


if __name__ == "__main__":
    import sys
    run(demo="--minimal" not in sys.argv)   # default: rich demo data; --minimal for the small dataset the automated tests use
