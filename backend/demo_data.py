"""Rich DEMO dataset (all fictional): 6 farmers, 7 buyers, 3 companies, ~35 listings, 30 days of backdated bids, transactions in
every status, wallet + points ledgers, orders, chats, notifications, offers and an admin audit trail, so every screen,
report and chart in a demo shows real-looking data. Ledgers are internally consistent (balances never negative, points
match the transaction states). Deterministic (seeded RNG). Used by `python seed.py` and `POST /api/dev/reset?mode=demo`.
Everything here is labelled demo data by the UI/README; none of it is real."""
import random
from datetime import timedelta
from decimal import Decimal as D, ROUND_HALF_UP

from sqlalchemy import select, func

from app import models as m
from app.core import hash_password
from app.models import now
from app.routes_upload import UPLOAD_DIR

Q = D("0.01")
PW = hash_password("Demo@1234")
R = random.Random(42)
BASE = {"Tomato": 2100, "Onion": 1700, "Rice": 2400, "Wheat": 2500, "Cotton": 7000, "Sugarcane": 340}


def ago(days=0.0, hours=0.0):
    return now() - timedelta(days=days, hours=hours)


# ----------------------------------------------------------------- crop pictures (generated SVG illustrations)
def _svg(crop: str) -> str:
    art = {
        "Tomato": ("#f8e6d8", "#f1c4aa", '<circle cx="150" cy="170" r="62" fill="#d6402f"/><circle cx="240" cy="190" r="52" fill="#e05a3a"/><circle cx="200" cy="120" r="46" fill="#c93a2b"/>'
                   '<path d="M150 112 l12 -16 l12 16 l-12 6z M240 146 l10 -14 l10 14 l-10 5z M200 80 l10 -14 l10 14 l-10 5z" fill="#2f7a3f"/>'),
        "Onion": ("#f1e6f4", "#dcc3e4", '<ellipse cx="150" cy="180" rx="62" ry="54" fill="#8c4a8f"/><ellipse cx="250" cy="175" rx="55" ry="48" fill="#a35ca6"/><ellipse cx="205" cy="115" rx="50" ry="44" fill="#7d3f80"/>'
                  '<path d="M150 126 q-4 -30 6 -48 M250 127 q4 -26 -4 -44 M205 71 q0 -26 8 -40" stroke="#4d8a4a" stroke-width="7" fill="none" stroke-linecap="round"/>'),
        "Rice": ("#f6efd2", "#ebd9a0", "".join(f'<path d="M{70 + i * 40} 270 q{(-1) ** i * 18} -110 {(-1) ** i * 36} -190" stroke="#c99a2e" stroke-width="5" fill="none"/>'
                                                 + "".join(f'<ellipse cx="{70 + i * 40 + (-1) ** i * (6 + j * 3)}" cy="{110 + j * 16}" rx="5" ry="10" fill="#e3b94a"/>' for j in range(7)) for i in range(8))),
        "Wheat": ("#f7efd8", "#e9d3a0", "".join(f'<path d="M{80 + i * 48} 275 L{80 + i * 48} 90" stroke="#b98a2a" stroke-width="5"/>'
                                                  + "".join(f'<ellipse cx="{80 + i * 48 + (-1) ** j * 9}" cy="{95 + j * 17}" rx="6" ry="12" fill="#d9a93a" transform="rotate({(-1) ** j * 25} {80 + i * 48} {95 + j * 17})"/>' for j in range(6)) for i in range(7))),
        "Cotton": ("#e3f0e1", "#c8e0c4", "".join(f'<circle cx="{110 + i * 70}" cy="{150 + (i % 2) * 24}" r="40" fill="#ffffff"/><circle cx="{98 + i * 70}" cy="{138 + (i % 2) * 24}" r="26" fill="#f4f6f3"/>'
                                                    f'<path d="M{110 + i * 70} {190 + (i % 2) * 24} L{110 + i * 70} 285" stroke="#5c8a4e" stroke-width="6"/>' for i in range(4))),
        "Sugarcane": ("#e4f0d6", "#c6e0aa", "".join(f'<rect x="{70 + i * 56}" y="40" width="22" height="240" rx="8" fill="#5a9a3c"/>'
                                                       + "".join(f'<rect x="{66 + i * 56}" y="{70 + j * 52}" width="30" height="7" rx="3" fill="#3d7a28"/>' for j in range(4)) for i in range(5))),
    }.get(crop, ("#e6f0e3", "#c9e0c3", '<circle cx="200" cy="150" r="70" fill="#4d8a4a"/><circle cx="150" cy="190" r="45" fill="#6aa65f"/><circle cx="250" cy="190" r="45" fill="#6aa65f"/>'))
    c1, c2, body = art
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="400" height="300"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs><rect width="400" height="300" fill="url(#g)"/>{body}</svg>')


def write_images():
    UPLOAD_DIR.mkdir(exist_ok=True)
    for crop in ["Tomato", "Onion", "Rice", "Wheat", "Cotton", "Sugarcane"]:
        (UPLOAD_DIR / f"demo-{crop.lower()}.svg").write_text(_svg(crop), encoding="utf-8")


# ----------------------------------------------------------------- the dataset
def populate(db):
    write_images()
    db.query(m.Listing).filter(m.Listing.description == "Demo history lot").delete()   # the minimal seed's bid-less placeholder lot
    U = {u.email or u.phone: u for u in db.execute(select(m.User)).scalars()}
    admin, agro = U["admin@agriconnect.demo"], U["agrotech@agriconnect.demo"]
    b1, b2, b3 = U["buyer1@agriconnect.demo"], U["buyer2@agriconnect.demo"], U["buyer3@agriconnect.demo"]
    ravi = U["9000000001"]

    def user(**kw):
        u = m.User(created_at=ago(kw.pop("age_days", 40)), **kw); db.add(u); db.flush(); return u

    # more farmers
    FARMERS = [(ravi, None)]
    for phone, name, lang, dist, st, lat, lon, crops, acres, det in [
        ("9000000002", "Lakshmi Devi", "kn", "Davangere", "Karnataka", 14.4644, 75.9218, ["Rice", "Cotton"], 8, "Canal irrigation, two seasons"),
        ("9000000003", "Mahesh Patil", "mr", "Belagavi", "Karnataka", 15.8497, 74.4977, ["Onion", "Sugarcane"], 12, "Drip irrigation, organic onions"),
        ("9000000004", "Anitha Reddy", "te", "Guntur", "Andhra Pradesh", 16.3067, 80.4365, ["Cotton", "Tomato"], 6.5, "Borewell, hybrid seeds"),
        ("9000000005", "Suresh Kumar", "ta", "Coimbatore", "Tamil Nadu", 11.0168, 76.9558, ["Tomato", "Sugarcane"], 5, "Polyhouse tomatoes"),
        ("9000000006", "Gurpreet Singh", "pa", "Ludhiana", "Punjab", 30.901, 75.8573, ["Wheat", "Rice"], 20, "Mechanised, certified seed")]:
        f = user(role="farmer", phone=phone, name=name, language=lang, state=st, district=dist, lat=lat, lon=lon, crops=crops, farm_acres=D(str(acres)), farming_details=det, profile_complete=True, verified=True)
        FARMERS.append((f, None))
    farmers = [f for f, _ in FARMERS]
    # more buyers (verified) + one suspended + an unverified company with starter data
    b5 = user(role="buyer", email="buyer5@agriconnect.demo", password_hash=PW, name="Mysuru Organic Foods", buyer_type="retailer", verified=True, state="Karnataka", district="Mysuru", lat=12.2958, lon=76.6394)
    b6 = user(role="buyer", email="buyer6@agriconnect.demo", password_hash=PW, name="Pune Agro Exports", buyer_type="wholesaler", verified=True, state="Maharashtra", district="Pune", lat=18.5204, lon=73.8567)
    user(role="buyer", email="suspended@agriconnect.demo", password_hash=PW, name="Suspended Trader (demo)", buyer_type="consumer", verified=True, suspended=True, state="Karnataka", district="Hubballi")
    b7 = user(role="buyer", email="buyer7@agriconnect.demo", password_hash=PW, name="Swift Trade Hub", buyer_type="wholesaler", verified=True, state="Karnataka", district="Bengaluru", lat=12.9716, lon=77.5946, age_days=12)
    kisan = user(role="company", email="kisan@agriconnect.demo", password_hash=PW, name="Kisan Rep", company_name="Kisan Seeds Co", verified=True)
    newco = U["newco@agriconnect.demo"]
    buyers = [b1, b2, b3, b5, b6]

    # ---------------- more products + offers (own catalogue per company)
    prods = {p.name: p for p in db.execute(select(m.Product)).scalars()}

    def prod(co, cat, name, price, fd, crops, specs):
        p = m.Product(company_id=co.id, category=cat, name=name, price=D(price), farmer_discount_pct=D(fd), crops=crops, specs=specs, stock=R.randint(40, 300)); db.add(p); db.flush(); prods[name] = p; return p
    prod(kisan, "seed", "Hybrid Onion Seeds (500 g)", 1250, 6, ["Onion"], {"yield": "130 qtl/acre", "maturity": "110 days", "pack": "500 g"})
    prod(kisan, "seed", "BT Cotton Seeds (450 g)", 810, 4, ["Cotton"], {"yield": "18 qtl/acre", "maturity": "150 days", "pack": "450 g"})
    prod(kisan, "seed", "Wheat Seed HD-2967 (40 kg)", 1480, 5, ["Wheat"], {"yield": "22 qtl/acre", "maturity": "135 days", "pack": "40 kg"})
    prod(kisan, "fertilizer", "DAP (50 kg)", 1350, 3, ["Rice", "Wheat", "Cotton"], {"nutrients": "18-46-0", "pack": "50 kg"})
    prod(kisan, "tool", "Battery Hedge Trimmer", 5200, 7, ["Sugarcane", "Cotton"], {"battery": "20 V", "warranty": "1 year", "weight": "2.4 kg"})
    prod(kisan, "equipment", "Rotary Weeder (manual)", 4400, 5, ["Rice", "Sugarcane"], {"width": "30 cm", "warranty": "1 year", "pack": "1 unit"})
    prod(newco, "fertilizer", "Organic Vermicompost (50 kg)", 620, 8, ["Tomato", "Onion", "Rice"], {"nutrients": "organic NPK", "pack": "50 kg"})
    prod(newco, "fertilizer", "Neem Cake (25 kg)", 780, 6, ["Tomato", "Cotton"], {"nutrients": "organic", "pack": "25 kg"})
    for co, name, title, pct, days in [(kisan, "Hybrid Onion Seeds (500 g)", "Rabi onion seed offer", 12, 50), (kisan, "DAP (50 kg)", "Sowing season DAP discount", 8, 40),
                                       (kisan, "Rotary Weeder (manual)", "Weeding season offer", 10, 35), (newco, "Organic Vermicompost (50 kg)", "Go organic: 15% off", 15, 60),
                                       (agro, "Manual Knapsack Sprayer 16 L", "Spray season deal", 8, 25)]:
        db.add(m.Offer(company_id=co.id, product_id=prods[name].id, title=title, discount_pct=D(pct), valid_until=ago(-days)))
    db.flush()

    # ---------------- listings + bids + transactions
    wallet = {b.id: [] for b in buyers}     # (time, amount, kind, ref, note)
    points = {f.id: [] for f in farmers}    # (time, points, kind, status, ref, note)
    notes, audits, chats = [], [], []
    txn_count = [0]

    def money(price, qty):
        return (D(str(price)) * D(str(qty)) / 100).quantize(Q, ROUND_HALF_UP)

    def make_listing(f, crop, qty, status, created_days, txn_status=None, accurate=True, winner=None, nbids=4):
        base = BASE[crop] * R.uniform(0.93, 1.07)
        exp, mn = D(str(round(base * 1.12, 0))), D(str(round(base * 0.9, 0)))
        created = ago(created_days, R.uniform(0, 5))
        live = status == "LIVE"
        ends = ago(-R.uniform(3, 30)) if live else created + timedelta(hours=R.uniform(5, 20))
        li = m.Listing(farmer_id=f.id, crop=crop, quantity_kg=D(qty), quality=R.choice(["A", "A", "B"]), harvest_date=created - timedelta(days=R.randint(1, 5)),
                       expected_price=exp, min_price=mn, state=f.state, district=f.district, lat=f.lat, lon=f.lon, images=[f"/uploads/demo-{crop.lower()}.svg"],
                       description=R.choice(["Fresh, graded, packed in 20 kg crates", "Sun-dried and cleaned, ready for pickup", "Hand-picked, no pesticide residue", "Uniform size, dispatch within 24 hours"]),
                       status=status, starts_at=created, ends_at=ends, event_seq=nbids, created_at=created)
        db.add(li); db.flush()
        points[f.id].append((created, 10, "listing", "CONFIRMED", f"listing:{li.id}", "Listed produce"))
        # bid history: ascending ladder per term, spread across the auction window
        pool = R.sample(buyers, k=min(len(buyers), max(3, nbids)))
        terms = {b.id: R.choice(["PICKUP", "PICKUP", "DELIVER"]) for b in pool}
        terms[pool[0].id], terms[pool[1].id] = "PICKUP", "DELIVER"   # both ladders always have bids (no empty order-book column)
        tops, last, revs, rows = {"PICKUP": float(mn), "DELIVER": float(mn)}, {}, {}, []
        span = (min(ends, now()) - created).total_seconds()
        n = nbids + 2
        for i in range(n):
            b = pool[i % len(pool)]; t = terms[b.id]
            tops[t] += R.choice([5, 10, 15, 25, 40]) if i else R.choice([20, 35, 50])
            when = created + timedelta(seconds=span * (0.08 + 0.84 * (i + 1) / (n + 1)))
            part = float(R.choice([1.0, 1.0, 1.0, 0.8, 0.6]))
            bid = m.Bid(listing_id=li.id, buyer_id=b.id, term=t, price=D(str(tops[t])).quantize(Q), quantity_kg=D(str(round(qty * part / 50) * 50 or qty)),
                        revision=revs.get((b.id, t), 0) + 1, status="ACTIVE", created_at=when)
            if (b.id, t) in last:
                last[(b.id, t)].status = "SUPERSEDED"
            last[(b.id, t)] = bid; revs[(b.id, t)] = bid.revision; db.add(bid); rows.append(bid)
            if i < len(pool):
                notes.append((li.farmer_id, when, "new_bid", f"New bid on {crop}: ₹{bid.price:,.0f}/qtl for {bid.quantity_kg:,.0f} kg ({t}) by {b.name}.", f"/listings/{li.id}", True))
        db.flush()
        active = sorted([b for b in last.values()], key=lambda b: -b.price)
        # the farmer rejected one earlier bid -- but never the only bid of a delivery term (both ladders must keep at least one bid)
        removable = [b for b in reversed(active) if sum(1 for x in active if x.term == b.term) >= 2]
        if len(active) > 2 and removable and status in ("LIVE", "SOLD"):
            old = removable[0]; old.status = "REJECTED"; old.reason = "Quantity too low"
            points[f.id].append((old.created_at + timedelta(minutes=30), 2, "respond", "CONFIRMED", f"bid:{old.id}", "Responded to a bid"))
            notes.append((old.buyer_id, old.created_at + timedelta(minutes=30), "rejected", f"Your bid on {crop} was rejected. You may bid again.", f"/listings/{li.id}", True))
            active = [b for b in active if b is not old]
        if status == "SOLD":
            win = None
            if winner is not None:
                win = next((b for b in active if b.buyer_id == winner.id), None)
            win = win or active[0]
            win.status = "ACCEPTED"
            for b in active:
                if b is not win:
                    b.status, b.reason = "REJECTED", "Listing sold to another bid"
            tc = max(b.created_at for b in rows) + timedelta(hours=R.uniform(0.5, 3))
            points[f.id].append((tc, 2, "respond", "CONFIRMED", f"bid:{win.id}", "Responded to a bid"))
            amount = money(win.price, win.quantity_kg)
            txn = m.Txn(listing_id=li.id, bid_id=win.id, farmer_id=f.id, buyer_id=win.buyer_id, quantity_kg=win.quantity_kg, price=win.price, amount=amount, term=win.term,
                        status=txn_status, expires_at=tc + timedelta(hours=24), created_at=tc)
            db.add(txn); db.flush(); txn_count[0] += 1
            buyer = next(b for b in buyers if b.id == win.buyer_id)
            sale_pts = int(amount // 100)
            notes.append((win.buyer_id, tc, "accepted", f"Your bid on {crop} was accepted! Pay ₹{amount:,.0f} within 24 h.", f"/transactions/{txn.id}", True))
            if txn_status in ("PAID", "DISPATCHED", "COMPLETED", "REFUNDED"):
                txn.paid_at = tc + timedelta(hours=R.uniform(1, 6)); txn.receipt_no = f"RCPT-{txn.paid_at:%y%m%d}-{txn.id:06X}"
                wallet[buyer.id].append((txn.paid_at, -amount, "PAY_BID", f"txn:{txn.id}", "Payment for accepted bid"))
                notes.append((f.id, txn.paid_at, "paid", f"Payment of ₹{amount:,.0f} received for transaction #{txn.id}. Please dispatch.", f"/transactions/{txn.id}", True))
            if txn_status in ("DISPATCHED", "COMPLETED"):
                txn.dispatched_at = txn.paid_at + timedelta(hours=R.uniform(4, 20))
                notes.append((buyer.id, txn.dispatched_at, "dispatched", f"Your {crop} has been dispatched/ready (#{txn.id}).", f"/transactions/{txn.id}", True))
            if txn_status == "COMPLETED":
                txn.completed_at = txn.dispatched_at + timedelta(hours=R.uniform(10, 40)); txn.accurate_confirmed = accurate
                points[f.id].append((txn.completed_at, sale_pts, "sale", "CONFIRMED", f"txn:{txn.id}", f"Sale of ₹{amount:,.0f}"))
                if accurate:
                    points[f.id].append((txn.completed_at, 20, "accurate", "CONFIRMED", f"txn:{txn.id}", "Buyer confirmed produce as described"))
                notes.append((f.id, txn.completed_at, "completed", f"Transaction #{txn.id} completed. Your points are confirmed.", f"/transactions/{txn.id}", True))
            elif txn_status in ("PAID", "DISPATCHED", "PENDING_PAYMENT"):
                points[f.id].append((tc, sale_pts, "sale", "PENDING", f"txn:{txn.id}", f"Sale of ₹{amount:,.0f} (pending until completion)"))
            elif txn_status == "REFUNDED":
                txn.cancel_reason = "Buyer changed plans before dispatch"
                wallet[buyer.id].append((txn.paid_at + timedelta(hours=3), amount, "REFUND", f"refund:{txn.id}", "Refund: buyer changed plans"))
                points[f.id].append((tc, sale_pts, "sale", "VOID", f"txn:{txn.id}", "Voided: sale refunded"))
                notes.append((buyer.id, txn.paid_at + timedelta(hours=3), "refund", f"₹{amount:,.0f} refunded to your wallet (#{txn.id}).", "/wallet", True))
            elif txn_status == "EXPIRED":
                txn.cancel_reason = "Unpaid for 24 hours"
                points[f.id].append((tc, sale_pts, "sale", "VOID", f"txn:{txn.id}", "Voided: unpaid"))
            elif txn_status == "CANCELLED":
                txn.cancel_reason = "Delivery location not workable"
                points[f.id].append((tc, sale_pts, "sale", "VOID", f"txn:{txn.id}", "Voided: cancelled"))
        # chat thread with the buyer who bid highest (every board lot has at least one conversation)
        cb = active[0].buyer_id if active else pool[0].id
        t0 = created + timedelta(hours=1)
        for k, (who, text) in enumerate([(cb, "Is this lot still available? Can I pick up on Friday?"), (f.id, "Yes, it is ready. Please come before noon."),
                                          (cb, "Thank you. Can you load 200 kg extra?"), (f.id, "Yes, that is fine.")][:R.choice([2, 4])]):
            chats.append((li.id, cb, who, text, t0 + timedelta(minutes=12 * k)))
        return li

    plans = {
        ravi: [("Tomato", 1000, "SOLD", 24, "COMPLETED", b2), ("Onion", 2000, "SOLD", 20, "COMPLETED", b1), ("Rice", 3000, "SOLD", 16, "COMPLETED", b3),
               ("Tomato", 800, "SOLD", 6, "DISPATCHED", b5), ("Onion", 1500, "SOLD", 3.5, "PAID", b6), ("Tomato", 600, "SOLD", 0.2, "PENDING_PAYMENT", b2),
               ("Rice", 2000, "SOLD", 11, "REFUNDED", b1), ("Tomato", 900, "LIVE", 0.3, None, None), ("Onion", 2500, "LIVE", 0.6, None, None), ("Rice", 2200, "UNSOLD", 9, None, None)],
        farmers[1]: [("Rice", 4000, "SOLD", 13, "COMPLETED", b6), ("Cotton", 1500, "SOLD", 8, "COMPLETED", b3), ("Rice", 2500, "SOLD", 4.5, "DISPATCHED", b1), ("Cotton", 1200, "LIVE", 0.4, None, None), ("Rice", 1800, "UNSOLD", 7, None, None)],
        farmers[2]: [("Onion", 3500, "SOLD", 19, "COMPLETED", b2), ("Sugarcane", 20000, "SOLD", 9, "COMPLETED", b5), ("Onion", 3000, "SOLD", 2.5, "PAID", b3), ("Sugarcane", 15000, "LIVE", 0.5, None, None), ("Onion", 2000, "UNSOLD", 12, None, None)],
        farmers[3]: [("Cotton", 2000, "SOLD", 14, "COMPLETED", b5), ("Tomato", 1100, "SOLD", 7, "COMPLETED", b6), ("Cotton", 1600, "SOLD", 0.6, "PENDING_PAYMENT", b1), ("Tomato", 700, "LIVE", 0.2, None, None), ("Tomato", 650, "SOLD", 5, "EXPIRED", b2)],
        farmers[4]: [("Tomato", 1200, "SOLD", 17, "COMPLETED", b1), ("Sugarcane", 12000, "SOLD", 10, "COMPLETED", b2), ("Tomato", 900, "SOLD", 2, "DISPATCHED", b3), ("Tomato", 1000, "LIVE", 0.7, None, None), ("Sugarcane", 8000, "SOLD", 6, "CANCELLED", b6)],
        farmers[5]: [("Wheat", 6000, "SOLD", 21, "COMPLETED", b3), ("Rice", 5000, "SOLD", 12, "COMPLETED", b6), ("Wheat", 4500, "SOLD", 3, "PAID", b5), ("Wheat", 5000, "LIVE", 0.3, None, None), ("Rice", 3500, "UNSOLD", 8, None, None)],
    }
    listings = []
    for f, plan in plans.items():
        for crop, qty, status, days, tx, win in plan:
            listings.append(make_listing(f, crop, qty, status, days, txn_status=tx, winner=win, accurate=not (crop == "Cotton" and days == 8)))
    # KrishiPool demo: one OPEN pool anyone nearby can join, and one pooled lot that is live (Ravi + Lakshmi, ~66 km apart)
    lak = farmers[1]
    db.add(m.Pool(crop="Rice", lead_id=lak.id, status="OPEN", lat=lak.lat, lon=lak.lon, created_at=ago(1.2)))
    pb = m.Pool(crop="Tomato", lead_id=ravi.id, status="LISTED", lat=ravi.lat, lon=ravi.lon, created_at=ago(0.6))
    db.add(pb); db.flush()
    pl = make_listing(ravi, "Tomato", 1600, "LIVE", 0.4, nbids=3)
    pl.pool_id, pl.quality = pb.id, "B"
    pl.description = "KrishiPool: 2 nearby farmers pooled 1,600 kg (Tomato, lowest declared grade B). Proceeds are split by quantity and grade."
    pb.listing_id = pl.id
    po = db.scalars(select(m.Pool).where(m.Pool.crop == "Rice")).first()
    db.add(m.PoolMember(pool_id=po.id, farmer_id=lak.id, quantity_kg=D(1000), quality="A", min_price=D(2200), joined_at=ago(1.2)))
    db.add(m.PoolMember(pool_id=pb.id, farmer_id=ravi.id, quantity_kg=D(800), quality="A", min_price=pl.min_price - D(50), joined_at=ago(0.6)))
    db.add(m.PoolMember(pool_id=pb.id, farmer_id=lak.id, quantity_kg=D(800), quality="B", min_price=pl.min_price, joined_at=ago(0.55)))
    db.flush()
    # a shill-style pattern for TrustShield: one buyer repeatedly out-bids ITSELF on one farmer's lots and never wins (planted, labelled demo data)
    for li in [x for x in listings if x.farmer_id == farmers[3].id and x.status in ("SOLD", "LIVE")][:3]:
        top = (db.scalar(select(func.max(m.Bid.price)).where(m.Bid.listing_id == li.id)) if li.status == "LIVE" else li.min_price) or li.min_price
        t0 = max(li.starts_at + timedelta(minutes=20), li.created_at)
        prev = None
        for k in range(5):
            top = top + D(str(R.choice([5, 10, 15] if li.status == "SOLD" else [10, 15, 20])))
            bid = m.Bid(listing_id=li.id, buyer_id=b7.id, term="PICKUP", price=top.quantize(Q), quantity_kg=li.quantity_kg, revision=k + 1,
                        status="ACTIVE", created_at=t0 + timedelta(minutes=7 * k))
            if prev is not None:
                prev.status = "SUPERSEDED"
            db.add(bid); prev = bid
        prev.status, prev.reason = ("REJECTED", "Listing sold to another bid") if li.status == "SOLD" else ("ACTIVE", None)
    db.flush()
    # one listing cancelled by admin (no bids), for the admin demo
    lc = m.Listing(farmer_id=farmers[5].id, crop="Wheat", quantity_kg=D(100000), quality="C", expected_price=D(9000), min_price=D(8000), state="Punjab", district="Ludhiana",
                   lat=30.901, lon=75.8573, images=["/uploads/demo-wheat.svg"], description="Unrealistic quantity and price", status="CANCELLED",
                   cancel_reason="Quantity and price look unrealistic (admin review)", created_at=ago(5), starts_at=ago(5), ends_at=ago(4.8))
    db.add(lc); db.flush()
    audits.append((ago(4.9), "cancel_listing", f"listing:{lc.id}", "Quantity and price look unrealistic (admin review)"))
    # one voided bid on a live lot (admin moderation)
    live_lots = [li for li in listings if li.status == "LIVE"]
    live_bids = db.execute(select(m.Bid).where(m.Bid.listing_id == live_lots[1].id, m.Bid.status == "ACTIVE").order_by(m.Bid.price.desc())).scalars().all()
    vb = next(b for b in live_bids if sum(1 for x in live_bids if x.term == b.term) >= 2)   # moderated bid is never a term's only bid
    vb.status, vb.reason = "VOIDED", "Suspected shill bid (buyer bids on every lot at the last second)"
    audits.append((ago(0.1), "void_bid", f"bid:{vb.id}", vb.reason))
    for u, d in [(b1, 38), (b2, 38), (b3, 37), (b5, 20), (b6, 19), (agro, 37), (kisan, 25)]:
        audits.append((ago(d), "verify_user", f"user:{u.id}", ""))
    audits.append((ago(6), "suspend_user", "user:suspended", "Repeated non-payment"))
    audits.append((ago(11), "cancel_txn", "txn:refund", "Buyer changed plans before dispatch"))

    # ---------------- store orders (farmers pay COD, can use points; buyers use wallet/COD)
    def best_offer(p):
        return db.execute(select(m.Offer).where(m.Offer.product_id == p.id, m.Offer.active.is_(True)).order_by(m.Offer.discount_pct.desc()).limit(1)).scalar_one_or_none()
    confirmed = {f.id: sum(p for _, p, k, s, *_ in points[f.id] if s == "CONFIRMED") for f in farmers}
    confirmed[ravi.id] += 50   # profile bonus already awarded by the base seed
    redeemed = {f.id: 0 for f in farmers}

    def order(u, pname, qty, days, status, pay, use_points=0):
        p = prods[pname]; gross = (p.price * qty).quantize(Q)
        fd = (gross * p.farmer_discount_pct / 100).quantize(Q) if u.role == "farmer" else D(0)
        off = best_offer(p); od = (gross * off.discount_pct / 100).quantize(Q) if off else D(0)
        after = gross - fd - od
        pts = 0
        if u.role == "farmer" and use_points:
            pts = int(min(use_points, int(after * 20 / 100), (confirmed[u.id] - redeemed[u.id]) // 2)); redeemed[u.id] += pts
        o = m.Order(user_id=u.id, product_id=p.id, offer_id=off.id if off else None, qty=qty, list_total=gross, farmer_discount=fd, offer_discount=od, points_used=pts,
                    total=after - D(pts), payment=pay, status=status, address=f"{u.district or 'Karnataka'} (demo address), India", created_at=ago(days))
        db.add(o); db.flush()
        if pts:
            points[u.id].append((ago(days), -pts, "redeem", "CONFIRMED", f"order:{o.id}", f"Redeemed on order #{o.id}"))
        if pay == "WALLET":
            wallet[u.id].append((ago(days), -o.total, "PAY_ORDER", f"order:{o.id}", f"Order #{o.id}"))
            if status == "CANCELLED":
                wallet[u.id].append((ago(days - 0.1), o.total, "REFUND", f"orderrefund:{o.id}", f"Refund order #{o.id}"))
        if status == "CANCELLED":
            p.stock += qty
        if p.company_id:
            notes.append((p.company_id, ago(days), "order", f"New order #{o.id}: {p.name} x{qty}", "/company", days > 1))
        if status != "PLACED" and status != "CANCELLED":
            notes.append((u.id, ago(days - 0.3), "order_status", f"Your order #{o.id} is now {status}.", "/store/orders", True))
        return o
    orders_plan = [
        (ravi, "Hybrid Tomato Seeds (10 g)", 4, 12, "DELIVERED", "COD", 120), (ravi, "Battery Knapsack Sprayer 16 L", 1, 7, "SHIPPED", "COD", 200), (ravi, "NPK 19:19:19 (25 kg)", 3, 2, "PACKED", "COD", 80),
        (ravi, "Drip Irrigation Kit (1 acre)", 1, 0.5, "PLACED", "COD", 150), (farmers[1], "Premium Paddy Seeds (5 kg)", 6, 9, "DELIVERED", "COD", 60), (farmers[1], "DAP (50 kg)", 4, 3, "SHIPPED", "COD", 40),
        (farmers[2], "Hybrid Onion Seeds (500 g)", 2, 10, "DELIVERED", "COD", 90), (farmers[2], "Rotary Weeder (manual)", 1, 2, "PLACED", "COD", 70), (farmers[3], "BT Cotton Seeds (450 g)", 5, 8, "DELIVERED", "COD", 50),
        (farmers[4], "Organic Vermicompost (50 kg)", 6, 5, "PACKED", "COD", 40), (farmers[5], "Wheat Seed HD-2967 (40 kg)", 10, 11, "DELIVERED", "COD", 150), (farmers[5], "Mini Power Tiller 7 HP", 1, 1, "PLACED", "COD", 200),
        (b1, "Solar Water Pump 2 HP", 1, 6, "DELIVERED", "WALLET", 0), (b2, "Drip Irrigation Kit (1 acre)", 1, 4, "SHIPPED", "WALLET", 0), (b3, "Battery Hedge Trimmer", 2, 3, "PACKED", "WALLET", 0),
        (b5, "Manual Knapsack Sprayer 16 L", 2, 2, "PLACED", "COD", 0), (b6, "Urea (45 kg)", 8, 9, "DELIVERED", "WALLET", 0), (b1, "Hybrid Onion Seeds (500 g)", 1, 5, "CANCELLED", "WALLET", 0),
    ]
    for args in orders_plan:
        order(*args)

    # ---------------- wallets: opening top-ups guarantee a non-negative balance; plus top-ups through the month
    for b in buyers:
        spend = sum(-a for _, a, k, *_ in wallet[b.id] if a < 0)
        wallet[b.id].append((ago(29), D(str(int((float(spend) * 1.3) // 10000 + 2) * 10000)), "TOPUP", "init", "Wallet top-up (sandbox)"))
        for d, amt in [(21, 20000), (12, 15000), (4, 25000)]:
            wallet[b.id].append((ago(d, R.uniform(0, 8)), D(amt), "TOPUP", f"d{d}", "Wallet top-up (sandbox)"))
        run, k = D(0), 0
        for when, amt, kind, ref, note in sorted(wallet[b.id], key=lambda x: x[0]):
            amt = D(amt).quantize(Q); run += amt
            assert run >= 0, (b.name, when, run)
            k += 1
            if kind == "TOPUP":
                pi = m.PaymentIntent(user_id=b.id, amount=amt, status="SUCCEEDED", provider="simulator", receipt_no=f"TOPUP-{when:%y%m%d}-{b.id:02X}{k:03X}", created_at=when); db.add(pi); db.flush()
                ref = pi.receipt_no
                notes.append((b.id, when, "payment_ok", f"Wallet top-up of ₹{amt:,.0f} successful (sandbox). Receipt {ref}.", "/wallet", True))
            db.add(m.WalletEntry(user_id=b.id, amount=amt, kind=kind, ref=ref, idem_key=f"demo:{b.id}:{k}:{kind}:{ref}", balance_after=run, note=note, created_at=when))
        if run < 5000:
            notes.append((b.id, ago(0.2), "low_balance", f"Wallet balance is low: ₹{run:,.0f}", "/wallet", False))

    # ---------------- points: profile bonus, ledger rows, daily-cap-safe (unique refs)
    for f in farmers[1:]:   # (the base seed already awarded the demo farmer's profile points)
        points[f.id].append((f.created_at + timedelta(minutes=5), 50, "profile", "CONFIRMED", "profile", "Profile completed"))
    for uid, rows in points.items():
        run = 0
        for when, pts, kind, status, ref, note in sorted(rows, key=lambda x: x[0]):
            if status != "VOID" and pts < 0:
                assert run + pts >= 0, (uid, run, pts)
            if status == "CONFIRMED":
                run += pts
            db.add(m.PointsEntry(user_id=uid, points=pts, kind=kind, status=status, ref=ref, note=note, created_at=when))

    # ---------------- notifications (some unread), chats, audit, settings
    welcome = [(f.id, f.created_at, "welcome", "Welcome to AgriConnect! Complete your profile to earn 50 points.", "/profile", True) for f in farmers]
    for uid, when, kind, text, link, read in notes + welcome:
        db.add(m.Notification(user_id=uid, kind=kind, text=text, link=link, read=read and R.random() > 0.25 if when < ago(0.5) else False, created_at=when))
    for lid, buyer_id, sender, text, when in chats:
        db.add(m.ChatMessage(listing_id=lid, buyer_id=buyer_id, sender_id=sender, text=text, created_at=when))
    # company-targeted notifications
    for co in (agro, kisan, newco):
        db.add(m.Notification(user_id=co.id, kind="order", text="New order placed for one of your products.", link="/company", read=False, created_at=ago(0.4)))
    sus = db.execute(select(m.User).where(m.User.email == "suspended@agriconnect.demo")).scalar_one()
    for when, action, target, reason in audits:
        target = target.replace("user:suspended", f"user:{sus.id}")
        db.add(m.AuditLog(actor_id=admin.id, action=action, target=target, reason=reason, created_at=when))
    db.flush()
    return {"farmers": len(farmers), "buyers": len(buyers) + 2, "listings": len(listings) + 1, "transactions": txn_count[0]}
