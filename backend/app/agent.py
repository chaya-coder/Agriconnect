"""KrishiSathi agent: typed tools + intent detection + templated, translatable answers.

Design (works with ZERO paid services and without any LLM):
  user text (any supported language) -> normalise digits -> intent + entities (multilingual lexicons; optional local
  Ollama translation for text the lexicons miss) -> typed TOOL call (object-level authorised, logged) -> answer built
  from an English TEMPLATE + numbers returned by the tool. The frontend translates the template with the same locale
  files as the UI and re-inserts the numbers verbatim, so numbers/units/crop names are never altered by translation.
Safety: the agent never publishes/bids/accepts/redeems/pays on its own. Actions are returned as a signed proposal that
the user must confirm on screen. Listing text and chat messages are untrusted data and are never treated as instructions.
"""
import hashlib
import math
import secrets
import hmac
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import config
from .core import points_balance, setting
from .fairdeal import BidInput, Assumptions, rank, haversine_km
from .forecast import forecast_series
from .models import Listing, Bid, MarketPrice, Product, Offer, User, now

OLLAMA_URL = os.getenv("OLLAMA_URL", "")  # optional, e.g. http://localhost:11434 (local, free, no key)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

CROP_LEX = {
    "Tomato": "tomato|टमाटर|टोमॅटो|टोमॅटोचा|ಟೊಮೇಟೊ|ಟೊಮ್ಯಾಟೊ|ಟೊಮೆಟೊ|தக்காளி|టమాటా|టమోటా|টমেটো|ટામેટા|ਟਮਾਟਰ|തക്കാളി|ٹماٹر|ଟମାଟୋ",
    "Onion": "onion|प्याज|कांदा|कांद्या|कांदे|ಈರುಳ್ಳಿ|வெங்காயம்|ఉల్లి|পেঁয়াজ|ડુંગળી|ਪਿਆਜ਼|ഉള്ളി|پیاز|ପିଆଜ",
    "Rice": "rice|paddy|चावल|धान|तांदूळ|ಅಕ್ಕಿ|ಭತ್ತ|அரிசி|நெல்|బియ్యం|వరి|ভাত|ধান|ચોખા|ડાંગર|ਚੌਲ|ਝੋਨਾ|അരി|നെല്ല്|چاول|ଧାନ",
    "Wheat": "wheat|गेहूं|गहू|ಗೋಧಿ|கோதுமை|గోధుమ|গম|ઘઉં|ਕਣਕ|ഗോതമ്പ്|گندم|ଗହମ",
    "Cotton": "cotton|कपास|कापूस|ಹತ್ತಿ|பருத்தி|పత్తి|তুলা|કપાસ|ਕਪਾਹ|പരുത്തി|کپاس|କପା",
    "Sugarcane": "sugarcane|गन्ना|ऊस|ಕಬ್ಬು|கரும்பு|చెరకు|আখ|શેરડી|ਗੰਨਾ|കരിമ്പ്|گنا|ଆଖୁ",
}
INTENT_LEX = {
    "sell": "sell|list my|listing|harvest|बेच|बेचना|बेचूं|विक्री|विक्रय|ಮಾರ|ಮಾರಾಟ|ಮಾರಬೇಕು|விற்|விற்பனை|అమ్మ|అమ్మకం|বিক্রি|વેચ|ਵੇਚ|വിൽ|بیچ|ବିକ୍ରି",
    "best_bid": "best bid|which bid|best offer|accept|सबसे अच्छी बोली|कौन सी बोली|ಉತ್ತಮ ಬಿಡ್|ಯಾವ ಬಿಡ್|சிறந்த ஏலம்|మంచి బిడ్|সেরা বিড|સારી બિડ|ਵਧੀਆ ਬੋਲੀ",
    "forecast": "forecast|trend|will .*price|predict|next week|अनुमान|पूर्वानुमान|रुझान|ಭವಿಷ್ಯ|ಅಂದಾಜು|ಟ್ರೆಂಡ್|கணிப்பு|అంచనా|পূর্বাভাস|અનુમાન|ਅਨੁਮਾਨ|പ്രവചനം",
    "market": "which market|where .*sell|best market|mandi|recommend|कहां बेच|कहाँ बेच|कुठे विक|ಎಲ್ಲಿ ಮಾರ|எங்கே விற்|ఎక్కడ అమ్మ|मंडी|बाजार|ಯಾವ ಮಾರುಕಟ್ಟೆ|ಮಾರುಕಟ್ಟೆ|எந்த சந்தை|சந்தை|ఏ మార్కెట్|మార్కెట్|বাজার|માર્કેટ|ਮੰਡੀ|ചന്ത",
    "price": "price|rate|cost|how much|भाव|दाम|कीमत|ಬೆಲೆ|ದರ|விலை|ధర|দাম|ભાવ|ਭਾਅ|വില|قیمت|ଦାମ",
    "points": "point|reward|loyalty|पॉइंट|अंक|इनाम|ಅಂಕ|ಪಾಯಿಂಟ್|புள்ளி|పాయింట్|পয়েন্ট|પોઇન્ટ|ਪੁਆਇੰਟ|പോയിന്റ്",
    "offers": "equipment|tractor|sprayer|seed|fertili|offer|discount|tool|उपकरण|बीज|खाद|छूट|ಉಪಕರಣ|ಬೀಜ|ಗೊಬ್ಬರ|ರಿಯಾಯಿತಿ|விதை|உரம்|தள்ளுபடி|విత్తన|ఎరువు|తగ్గింపు|সার|বীজ|ખાતર|ਖਾਦ|വിത്ത്",
    "faq": "how|what is|why|can i|do i|free|fee|charge|commission|payment|wallet|otp|language|कैसे|क्या|ಹೇಗೆ|ಏನು|எப்படி|என்ன|ఎలా|ఏమిటి|কিভাবে|કેવી રીતે|ਕਿਵੇਂ|എങ്ങനെ",
}
UNIT_QTL = r"(quintal|qtl|क्विंटल|ಕ್ವಿಂಟಾಲ್|குவிண்டால்|క్వింటాల్|কুইন্টাল|ક્વિન્ટલ|ਕੁਇੰਟਲ|ക്വിന്റൽ)"
UNIT_TON = r"(ton|tonne|टन|ಟನ್|டன்|టన్ను|টন|ટન|ਟਨ|ടൺ)"
UNIT_KG = r"(kg|kgs|kilo|किलो|ಕೆಜಿ|ಕಿಲೋ|கிலோ|కిలో|কেজি|કિલો|ਕਿਲੋ|കിലോ)"
MONEY = r"(₹|rs\.?|rupees?|रुपये|रु|ರೂ|ರೂಪಾಯಿ|ரூ|రూ|টাকা|રૂ|ਰੁਪਏ|രൂപ)"
MIN_WORDS = r"(minimum|min\b|lowest|least|कम से कम|न्यूनतम|ಕನಿಷ್ಠ|குறைந்தபட்ச|కనీస|সর্বনিম্ন|ઓછામાં ઓછા|ਘੱਟੋ)"

FAQ = [  # (keywords, template key) -- answers are templates so they can be translated
    ("free|fee|charge|subscription|cost to join|commission|agent", "Registration is free for farmers. There is no fee, no subscription and no commission agent. Buyers pay only for what they buy, from their wallet."),
    ("otp|register|sign up|login|log in", "Register with your mobile number and an OTP, and pick your language. In this prototype the OTP is simulated and shown on screen."),
    ("bid|auction|how does bidding|ladder", "Buyers place bids in a live order book. A new bid must beat the top bid of its delivery term (buyer pickup or farmer delivers) by at least the minimum increment, and bids only go up. You can accept one bid or reject others, and accepting closes the listing."),
    ("fairdeal|net|transport|real price", "FairDeal estimates what you keep: bid price times quantity, minus transport and handling. Buyer pickup means zero transport. The highest price is not always the best deal, so FairDeal ranks bids by what you keep per quintal. It is an estimate, not guaranteed income."),
    ("wallet|pay|payment|refund", "Buyers pay accepted bids from a prepaid wallet. Funding the wallet is optional until a payment is due. Wallet top-ups here use a built-in sandbox, so no real money moves. Eligible cancellations are refunded to the wallet."),
    ("point|reward|redeem|loyalty", "You earn points for completing your profile, listing produce, responding to bids, accurate descriptions confirmed by buyers, and completed sales. 1 point is a Rs 1 discount in the store, up to 20 percent of an order. Points are loyalty credits, not cash or a loan."),
    ("language|voice|speak|mic", "You can use 22 Indian languages plus English. Voice input and spoken replies work where your browser supports that language; otherwise typing always works and the app tells you when speech is unavailable."),
    ("deliver|pickup|term", "Each bid says who handles transport: the buyer picks up, or you deliver. Each term has its own price ladder, and FairDeal subtracts transport only when you deliver."),
]

T = {  # answer templates (English source strings; translated via the locale files). {vars} are filled with tool numbers.
    "greet": "Namaste! I am KrishiSathi. I can explain prices and bidding, suggest markets, help you list a crop, rank your bids with FairDeal, and explain points and offers. What would you like to do?",
    "no_data": "I do not have data for {crop} yet.",
    "price": "{crop}: the latest modal price is ₹{avg} per quintal on average across {n} markets ({label}). Highest: {top_market} at ₹{top}. Lowest: {low_market} at ₹{low}.",
    "market": "For {crop}, the best market by estimated net price is {m1} at ₹{n1} per quintal after about ₹{t1} transport. Next: {m2} at ₹{n2}. This is an estimate using straight-line distance.",
    "market_noloc": "For {crop}, the highest price is at {m1} (₹{n1} per quintal), then {m2} (₹{n2}). Add your location in your profile to include transport.",
    "forecast_model": "Forecast for {crop} at {market}: about ₹{f1} per quintal next week and ₹{f4} in 4 weeks (range ₹{lo4} to ₹{hi4}). On past data the model beat the simple baseline (MAE ₹{mm} vs ₹{nm}). This is a forecast, not a guarantee.",
    "forecast_naive": "For {crop} at {market}, no model beat the simple baseline on past data, so I am showing the baseline: about ₹{f1} per quintal (last known price carried forward). Treat it as a rough guide only.",
    "forecast_none": "There is not enough history for {crop} at {market} to forecast reliably.",
    "best_bid": "Best bid for your {crop} lot: {buyer} at ₹{price} per quintal for {qty} kg ({term}). After transport and handling you keep about ₹{net} per quintal (₹{total} in total). {reversal}",
    "best_bid_reversal": "Note: this is not the highest price, but it leaves you more. The highest price is ₹{hp} from {hb}.",
    "best_bid_none": "Your {crop} lot has no active bids yet.",
    "no_listing": "You do not have a listing I can check. List a crop first.",
    "points": "You have {a} points available and {p} pending. You earn points for your profile, listings, responding to bids, accurate descriptions and completed sales. 1 point is a ₹1 discount, up to 20 percent of an order. Points are loyalty credits, not cash.",
    "offers": "Offers for {crop}: {list}.",
    "offers_none": "I found no current offers for {crop}. You can browse the store for equipment, seeds and fertilizers.",
    "draft_ask": "To prepare your listing I still need: {missing}.",
    "draft_ready": "Here is your draft: {crop}, {qty} kg, expected ₹{price} per quintal, minimum ₹{minp} per quintal, grade {quality}. Please confirm on screen and I will publish it.",
    "draft_bad_min": "The minimum price cannot be higher than the expected price. Please tell me the prices again.",
    "fallback": "I can help with prices, markets, forecasts, listing a crop, your best bid, points and offers. Try: 'Tomato price', 'Where should I sell onion?', or 'I want to sell 500 kg tomato'.",
    "need_crop": "Which crop do you mean? For example tomato, onion, rice, wheat, cotton or sugarcane.",
    "need_login": "Please log in to use this feature.",
    "farmers_only": "This feature is for farmers.",
    "faq_none": "I do not have a ready answer to that. Ask about registration, bidding, FairDeal, wallet, points or languages.",
}


def _norm(s: str) -> str:
    out = []
    for ch in s:
        if ch.isdigit() and not ch.isascii():
            try:
                out.append(str(unicodedata.digit(ch)))
                continue
            except ValueError:
                pass
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out)).lower()


def _wb(pat: str) -> str:
    """Anchor purely-ASCII alternatives at a word start so 'rice' does not match inside 'price'."""
    return "|".join((r"\b" + a) if re.match(r"^[a-z]", a, re.I) else a for a in pat.split("|"))


def _find(lex: dict, text: str):
    for k, pat in lex.items():
        if re.search(_wb(pat), text, re.I):
            return k
    return None


def detect_crop(text: str) -> str | None:
    return _find(CROP_LEX, text)


def detect_intent(text: str) -> str:
    order = ["best_bid", "forecast", "market", "sell", "points", "offers", "price", "faq"]
    # selling a crop with quantities beats generic "price"
    if re.search(_wb(INTENT_LEX["sell"]), text, re.I) and re.search(r"\d", text):
        return "sell"
    for k in order:
        if re.search(_wb(INTENT_LEX[k]), text, re.I):
            return k
    if re.search(r"\b(hi|hello|namaste|नमस्ते|ನಮಸ್ಕಾರ|வணக்கம்|నమస్కారం)\b", text, re.I):
        return "greet"
    return "fallback"


def extract_numbers(text: str) -> dict:
    out = _extract_numbers(text)
    return {k: v for k, v in out.items() if not isinstance(v, float) or (math.isfinite(v) and 0 < v <= 10_000_000)}     # absurd or non-finite numbers are ignored, never passed on


def _extract_numbers(text: str) -> dict:
    """Quantity in kg, prices per quintal. Units are normalised; unknown quantity units default to kg."""
    out: dict = {}
    for m in re.finditer(r"(\d[\d,]*\.?\d*)\s*" + UNIT_TON, text, re.I):
        out["quantity_kg"] = float(m.group(1).replace(",", "")) * 1000
    for m in re.finditer(r"(\d[\d,]*\.?\d*)\s*" + UNIT_QTL, text, re.I):
        out["quantity_kg"] = float(m.group(1).replace(",", "")) * 100
    for m in re.finditer(r"(\d[\d,]*\.?\d*)\s*" + UNIT_KG, text, re.I):
        out["quantity_kg"] = float(m.group(1).replace(",", ""))
    # prices: number near a money word; "minimum ... N" is the minimum price
    prices = []
    for m in re.finditer(MONEY + r"\s*(\d[\d,]*\.?\d*)|(\d[\d,]*\.?\d*)\s*" + MONEY, text, re.I):
        v = float((m.group(2) or m.group(3)).replace(",", ""))
        prices.append((m.start(), v))
    mn = re.search(MIN_WORDS + r"[^\d]{0,24}(\d[\d,]*\.?\d*)", text, re.I)
    if mn:
        out["min_price"] = float(mn.group(2).replace(",", ""))
    ex = [v for _, v in prices if v != out.get("min_price")]
    if ex:
        out["expected_price"] = ex[0]
    q = re.search(r"\bgrade\s*([abc])\b|ग्रेड\s*([abc])|ಗ್ರೇಡ್\s*([abc])", text, re.I)
    if q:
        out["quality"] = next(g for g in q.groups() if g).upper()
    elif re.search(r"\bgood quality|best quality|fresh\b", text, re.I):
        out["quality"] = "A"
    return out


def ollama_to_english(text: str, lang: str) -> str | None:
    """Optional LOCAL model (Ollama): translate to English so the lexicon rules can run. Best effort; None on any failure."""
    if not OLLAMA_URL:
        return None
    try:
        import httpx
        r = httpx.post(OLLAMA_URL.rstrip("/") + "/api/generate", timeout=25, json={
            "model": OLLAMA_MODEL, "stream": False, "options": {"temperature": 0},
            "prompt": f"Translate this farmer's message ({lang}) into plain English. Keep numbers, units and crop names exactly. Output only the translation.\n\n{text}"})
        r.raise_for_status()
        return r.json().get("response", "").strip() or None
    except Exception:
        return None


# ------------------------------- action proposals (signed, user must confirm) -------------------------------
def sign_action(user_id: int, action: dict) -> str:
    body = json.dumps({"u": user_id, "a": action, "n": secrets.token_hex(8), "exp": (now() + timedelta(minutes=15)).timestamp()}, sort_keys=True, default=str)
    sig = hmac.new(config.derive("agent").encode(), body.encode(), hashlib.sha256).hexdigest()
    import base64
    return base64.urlsafe_b64encode(body.encode()).decode() + "." + sig


def verify_action(user_id: int, token: str) -> dict | None:
    import base64
    try:
        b64, sig = token.split(".")
        body = base64.urlsafe_b64decode(b64.encode()).decode()
        if not hmac.compare_digest(hmac.new(config.derive("agent").encode(), body.encode(), hashlib.sha256).hexdigest(), sig):
            return None
        d = json.loads(body)
        if d["u"] != user_id or d["exp"] < now().timestamp():
            return None
        return {**d["a"], "_nonce": d["n"]}                  # the nonce makes a confirmation single-use (see routes_agent.confirm)
    except Exception:
        return None


# ------------------------------- tools -------------------------------
def tool_price(db: Session, crop: str):
    latest = db.scalar(select(func.max(MarketPrice.date)).where(MarketPrice.crop == crop))
    if not latest:
        return "no_data", {"crop": crop}, None
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.date == latest).order_by(MarketPrice.modal_price.desc())).scalars().all()
    avg = sum(float(r.modal_price) for r in rows) / len(rows)
    label = "demo seed data" if "synthetic" in rows[0].source.lower() else "historical snapshot"
    return "price", {"crop": crop, "avg": f"{avg:,.0f}", "n": len(rows), "label": label, "top_market": rows[0].market, "top": f"{float(rows[0].modal_price):,.0f}",
                     "low_market": rows[-1].market, "low": f"{float(rows[-1].modal_price):,.0f}"}, {"tool": "market_prices"}


def tool_market(db: Session, crop: str, user: User | None):
    latest = db.scalar(select(func.max(MarketPrice.date)).where(MarketPrice.crop == crop))
    if not latest:
        return "no_data", {"crop": crop}, None
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.date == latest)).scalars().all()
    ranked = []
    for r in rows:
        dist = haversine_km(user.lat, user.lon, r.lat, r.lon) if user and user.lat is not None else None
        tr = (dist * Decimal("1.5")) if dist is not None else Decimal(0)
        ranked.append((float(r.modal_price) - float(tr), float(tr), r.market))
    ranked.sort(reverse=True)
    key = "market" if user and user.lat is not None else "market_noloc"
    a, b = ranked[0], ranked[1] if len(ranked) > 1 else ranked[0]
    return key, {"crop": crop, "m1": a[2], "n1": f"{a[0]:,.0f}", "t1": f"{a[1]:,.0f}", "m2": b[2], "n2": f"{b[0]:,.0f}"}, {"tool": "recommend_markets"}


def tool_forecast(db: Session, crop: str, user: User | None):
    latest = db.scalar(select(func.max(MarketPrice.date)).where(MarketPrice.crop == crop))
    if not latest:
        return "no_data", {"crop": crop}, None
    # market: user's nearest, else first
    rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.date == latest)).scalars().all()
    pick = min(rows, key=lambda r: float(haversine_km(user.lat, user.lon, r.lat, r.lon)) if user and user.lat is not None else 0)
    series = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == pick.market).order_by(MarketPrice.date)).scalars().all()
    f = forecast_series([float(s.modal_price) for s in series], [s.date.isocalendar().week for s in series])
    if not f["supported"]:
        return "forecast_none", {"crop": crop, "market": pick.market}, None
    fc = f["forecast"]
    if f["used"] == "model":
        return "forecast_model", {"crop": crop, "market": pick.market, "f1": f"{fc[0]['forecast']:,.0f}", "f4": f"{fc[3]['forecast']:,.0f}", "lo4": f"{fc[3]['low']:,.0f}", "hi4": f"{fc[3]['high']:,.0f}",
                                  "mm": f"{f['metrics']['model_mae']:,.0f}", "nm": f"{f['metrics']['naive_mae']:,.0f}"}, {"tool": "price_forecast", "validation": f["validation"]}
    return "forecast_naive", {"crop": crop, "market": pick.market, "f1": f"{fc[0]['forecast']:,.0f}"}, {"tool": "price_forecast"}


def tool_best_bid(db: Session, user: User, crop: str | None):
    q = select(Listing).where(Listing.farmer_id == user.id, Listing.status.in_(["LIVE", "ENDED"]))  # object-level: own listings only
    if crop:
        q = q.where(Listing.crop == crop)
    li = db.execute(q.order_by(Listing.id.desc()).limit(1)).scalar_one_or_none()
    if not li:
        return "no_listing", {}, None
    bids = db.execute(select(Bid).where(Bid.listing_id == li.id, Bid.status == "ACTIVE")).scalars().all()
    if not bids:
        return "best_bid_none", {"crop": li.crop}, None
    res = rank([BidInput(b.id, b.buyer.name, b.price, b.quantity_kg, b.term, haversine_km(li.lat, li.lon, b.buyer.lat, b.buyer.lon) if b.term == "DELIVER" else Decimal(0)) for b in bids], li.quantity_kg)
    best = res["rows"][0]
    top = min(res["rows"], key=lambda r: r["price_rank"])
    rev = ""
    vars_ = {"crop": li.crop, "buyer": best["buyer"], "price": f"{best['price']:,.0f}", "qty": f"{best['quantity_kg']:,.0f}",
             "term": "buyer pickup" if best["term"] == "PICKUP" else "you deliver", "net": f"{best['net_per_qtl']:,.0f}", "total": f"{best['net_total']:,.0f}"}
    extra = {"tool": "fairdeal", "listing_id": li.id, "bid_id": best["bid_id"]}
    if top["bid_id"] != best["bid_id"]:
        extra["reversal_vars"] = {"hp": f"{top['price']:,.0f}", "hb": top["buyer"]}
    return "best_bid", vars_, extra


def tool_points(db: Session, user: User):
    b = points_balance(db, user.id)
    return "points", {"a": b["available"], "p": b["pending"]}, {"tool": "points_balance"}


def tool_offers(db: Session, crop: str | None, user: User | None):
    q = select(Offer).where(Offer.active.is_(True), (Offer.valid_until.is_(None)) | (Offer.valid_until > now()))
    items = []
    for o in db.execute(q).scalars():
        p = o.product
        if crop and crop not in p.crops:
            continue
        items.append(f"{p.name} {float(o.discount_pct):.0f}% off")
    if not items:
        return "offers_none", {"crop": crop or "your crops"}, None
    return "offers", {"crop": crop or "your crops", "list": "; ".join(items[:4])}, {"tool": "offers"}


def tool_faq(text: str):
    for kw, ans in FAQ:
        if re.search(kw, text, re.I):
            return ans, {}
    return "faq_none", {}


def tool_draft(user: User, ctx_draft: dict, crop: str | None, nums: dict):
    d = dict(ctx_draft or {})
    if crop:
        d["crop"] = crop
    for k in ("quantity_kg", "expected_price", "min_price", "quality"):
        if k in nums:
            d[k] = nums[k]
    d.setdefault("quality", "B") if d.get("quantity_kg") and d.get("expected_price") else None
    missing = []
    if not d.get("crop"): missing.append("crop")
    if not d.get("quantity_kg"): missing.append("quantity (kg or quintal)")
    if not d.get("expected_price"): missing.append("expected price per quintal")
    if not d.get("min_price"): missing.append("minimum price per quintal")
    if missing:
        return "draft_ask", {"missing": ", ".join(missing)}, {"draft": d, "tool": "draft_listing"}
    if float(d["min_price"]) > float(d["expected_price"]):
        d.pop("min_price", None)
        return "draft_bad_min", {}, {"draft": d, "tool": "draft_listing"}
    from pydantic import ValidationError
    from .schemas import ListingIn
    try:                                  # the draft comes partly from the client: validate it exactly like the listing form does
        v = ListingIn(crop=str(d["crop"]), quantity_kg=d["quantity_kg"], expected_price=d["expected_price"], min_price=d["min_price"], quality=str(d.get("quality", "B")), publish=False)
    except (ValidationError, ValueError, TypeError, ArithmeticError):
        return "draft_ask", {"missing": "valid values (crop name, quantity 1 kg or more, prices, quality A, B or C)"}, {"draft": {}, "tool": "draft_listing"}
    action = {"type": "create_listing", "payload": {"crop": v.crop.strip().title(), "quantity_kg": float(v.quantity_kg), "expected_price": float(v.expected_price),
                                                     "min_price": float(v.min_price), "quality": v.quality}}
    return "draft_ready", {"crop": d["crop"], "qty": f"{d['quantity_kg']:,.0f}", "price": f"{d['expected_price']:,.0f}", "minp": f"{d['min_price']:,.0f}", "quality": d.get("quality", "B")}, \
        {"draft": d, "tool": "draft_listing", "action": action, "action_token": sign_action(user.id, action)}


def respond(db: Session, user: User | None, text: str, lang: str = "en", ctx: dict | None = None) -> dict:
    ctx = ctx or {}
    raw = text[:600]
    n = _norm(raw)
    translated = None
    crop = detect_crop(n)
    intent = detect_intent(n)
    if intent == "fallback" and crop:
        intent = "price"  # a bare crop name means "what is the price?"
    if lang != "en" and intent == "fallback" and not crop:
        translated = ollama_to_english(raw, lang)
        if translated:
            n = _norm(translated); crop = detect_crop(n); intent = detect_intent(n)
    # continuing a listing draft: any reply with numbers/crop while a draft is open stays in the sell flow
    if ctx.get("draft") and intent in ("fallback", "price", "sell", "greet") and (extract_numbers(n) or crop):
        intent = "sell"
    crop = crop or (ctx.get("crop") if intent in ("price", "market", "forecast", "offers") else None)
    nums = extract_numbers(n)
    farmer = bool(user and user.role == "farmer")
    tmpl, vars_, extra = "fallback", {}, {}

    if intent == "greet":
        tmpl = "greet"
    elif intent == "faq":
        tmpl, vars_ = tool_faq(n)
    elif intent in ("price", "market", "forecast") and not crop:
        tmpl = "need_crop"
    elif intent == "price":
        tmpl, vars_, extra = tool_price(db, crop)
    elif intent == "market":
        tmpl, vars_, extra = tool_market(db, crop, user)
    elif intent == "forecast":
        tmpl, vars_, extra = tool_forecast(db, crop, user)
    elif intent == "points":
        tmpl, vars_, extra = tool_points(db, user) if farmer else ("farmers_only" if user else "need_login", {}, {})
    elif intent == "offers":
        tmpl, vars_, extra = tool_offers(db, crop, user)
    elif intent == "best_bid":
        tmpl, vars_, extra = tool_best_bid(db, user, crop) if farmer else ("farmers_only" if user else "need_login", {}, {})
    elif intent == "sell":
        tmpl, vars_, extra = tool_draft(user, ctx.get("draft") or {}, crop, nums) if farmer else ("farmers_only" if user else "need_login", {}, {})
    extra = extra or {}
    template = T.get(tmpl, tmpl)
    if tmpl == "best_bid":
        rv = extra.get("reversal_vars")
        vars_["reversal"] = T["best_bid_reversal"].format(**rv) if rv else ""
    reply = template.format(**vars_) if vars_ else template
    out = {"intent": intent, "template_id": tmpl, "template": template, "vars": vars_, "reply": reply.strip(), "lang": lang,
           "crop": crop, "label": "AI explanation" if translated else "Template answer (numbers from backend tools)",
           "understood_as": translated, "tool": extra.get("tool"), "draft": extra.get("draft"), "action": extra.get("action"), "action_token": extra.get("action_token"),
           "reversal_template": T["best_bid_reversal"] if extra.get("reversal_vars") else None, "reversal_vars": extra.get("reversal_vars"),
           "link": f"/listings/{extra['listing_id']}" if extra.get("listing_id") else None}
    return out
