"""Builds the AgriConnect Study Guide as HTML (then rendered to PDF by html_to_pdf.mjs). Usage:
   .venv/Scripts/python scripts/study/build_study_guide.py [out.html]"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diagrams import *  # noqa: E402,F401
import data  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "docs" / "study_guide.html"
PAGES = {}   # filled by the second pass: heading id -> page number
CH, FIG, TAB = [0], [0], [0]
TOC = []


def chapter(title, part=None):
    CH[0] += 1
    cid = f"c{CH[0]}"
    TOC.append((1, cid, f"{CH[0]}. {title}"))
    return f'<section class="chapter"><div class="chno">{"PART " + part if part else ""}</div><h1 id="{cid}">{CH[0]}. {esc(title)}</h1>'


def h2(title):
    hid = f"h{len(TOC)}"
    TOC.append((2, hid, title))
    return f'<h2 id="{hid}">{esc(title)}</h2>'


def h3(t):
    return f"<h3>{esc(t)}</h3>"


def p(t):
    return f"<p>{t}</p>"


def ul(items, cls=""):
    return f'<ul class="{cls}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(items):
    return "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def callout(kind, t, title=None):
    names = {"why": "Why we built it this way", "remember": "Remember", "viva": "Viva tip", "warn": "Be honest about this", "try": "Try it"}
    return f'<div class="call {kind}"><b>{title or names[kind]}</b><div>{t}</div></div>'


def fig(svg_markup, caption):
    FIG[0] += 1
    return f'<figure>{svg_markup}<figcaption><b>Figure {FIG[0]}.</b> {caption}</figcaption></figure>'


def table(headers, rows, cls="", widths=None):
    TAB[0] += 1
    th = "".join(f"<th{f' style=width:{widths[i]}' if widths else ''}>{h}</th>" for i, h in enumerate(headers))
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def code(t):
    return f"<pre>{esc(t)}</pre>"


C = lambda t: f"<code>{esc(t)}</code>"  # noqa: E731

# ============================================================================ diagrams
def d_ecosystem():
    b = box(250, 105, 180, 90, "AgriConnect AI\nplatform", GREEN, GREEN, 15, "700", tcolor="#fff")
    b += box(10, 12, 190, 62, "FARMER", GREEN_XL, GREEN, 13, "700", sub="lists crops · accepts bids · earns points")
    b += box(480, 12, 190, 62, "BUYER", AMBER_L, AMBER, 13, "700", sub="bids live · prepaid wallet · pays")
    b += box(10, 226, 190, 62, "COMPANY", BLUE_L, BLUE, 13, "700", sub="sells inputs · sponsors offers")
    b += box(480, 226, 190, 62, "ADMIN", RED_L, RED, 13, "700", sub="verifies · moderates · audits")
    b += arrow(130, 74, 270, 108, "list · accept · reject", GREEN)
    b += arrow(480, 62, 400, 108, "bid · raise · pay", GREEN)
    b += arrow(130, 226, 270, 192, "products · offers", GREEN)
    b += arrow(480, 238, 400, 192, "verify · void · refund", GREEN)
    return svg(680, 300, b)


def d_layers():
    b = ""
    layers = [("BROWSER  (Next.js 16 · React 19 · TypeScript · Tailwind)", GREEN_XL, GREEN, ["Pages & screens", "i18n (23 languages)", "Chart.js reports", "Web Speech API"]),
              ("API  (FastAPI · Pydantic · JWT)", AMBER_L, AMBER, ["REST /api/*", "WebSocket /ws", "Role + owner checks", "Input validation"]),
              ("SERVICES  (plain Python modules)", BLUE_L, BLUE, ["bidding.py", "transactions.py", "wallet/points ledgers", "fairdeal · forecast · agent"]),
              ("DATABASE  (PostgreSQL 16)", RED_L, RED, ["16 tables", "row locks", "partial unique indexes", "append-only ledgers"]),
              ("LOCAL FREE AI  (optional services)", "#efe9fb", "#5b3fa0", ["NLLB-200 translation", "MMS-TTS Kannada voice", "Chronos-Bolt Tiny (forecast service)", "Ollama LLM (optional)"])]
    y = 6
    for title, fill, stroke, items in layers:
        b += f'<rect x="4" y="{y}" width="672" height="58" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>' + text(14, y + 17, title, 11, "start", INK, "700")
        for i, it in enumerate(items):
            b += box(14 + i * 165, y + 24, 156, 26, it, "#fff", stroke, 10, "500", rx=6)
        y += 68
    for yy in (64, 132, 200, 268):
        b += arrow(340, yy, 340, yy + 10, "", MUTED)
    return svg(680, 350, b)


def d_request():
    b = ""
    steps = [("Browser\nclick", GREEN_XL), ("Router\n(role check)", AMBER_L), ("Service\n(rules + DB\ntransaction)", BLUE_L), ("PostgreSQL\n(row lock)", RED_L), ("COMMIT", GREEN_XL), ("after_commit\nevents", AMBER_L), ("WebSocket\nbroadcast", BLUE_L)]
    x = 6
    for i, (t, f) in enumerate(steps):
        b += box(x, 20, 84, 64, t, f, GREEN, 10, "600")
        if i < len(steps) - 1:
            b += arrow(x + 84, 52, x + 96, 52, "", GREEN, marker="ag")
        x += 96
    b += text(340, 112, "Events are queued on the DB session and published only AFTER the commit succeeds, so clients never see a bid that was rolled back.", 10, "middle", MUTED, italic=True)
    return svg(680, 124, b)


def d_er():
    tables = {
        "users": (270, 130, 110, 44), "otps": (20, 20, 100, 30), "listings": (140, 220, 110, 44), "bids": (300, 255, 100, 44), "transactions": (450, 205, 120, 44),
        "wallet_entries": (560, 110, 115, 32), "payment_intents": (560, 60, 115, 32), "points_entries": (560, 160, 115, 32), "notifications": (20, 85, 100, 32),
        "chat_messages": (20, 235, 110, 32), "audit_log": (20, 150, 100, 32), "settings": (20, 300, 100, 30), "products": (300, 20, 100, 32), "offers": (430, 20, 90, 32),
        "orders": (430, 100, 90, 32), "market_prices": (560, 300, 115, 32)}
    b = ""
    rel = [("users", "listings", "1:N"), ("listings", "bids", "1:N"), ("users", "bids", "1:N"), ("listings", "transactions", "1:1"), ("bids", "transactions", "1:1"), ("users", "wallet_entries", "1:N"),
           ("users", "points_entries", "1:N"), ("users", "notifications", "1:N"), ("listings", "chat_messages", "1:N"), ("users", "products", "1:N"), ("products", "offers", "1:N"),
           ("users", "orders", "1:N"), ("products", "orders", "1:N"), ("users", "payment_intents", "1:N"), ("users", "audit_log", "1:N")]
    for a, c, lab in rel:
        ax, ay, aw, ah_ = tables[a]
        cx, cy, cw, ch_ = tables[c]
        b += f'<line x1="{ax + aw / 2}" y1="{ay + ah_ / 2}" x2="{cx + cw / 2}" y2="{cy + ch_ / 2}" stroke="{LINE}" stroke-width="1.3"/>'
    for name, (x, y, w, h) in tables.items():
        fill, stroke = (GREEN, GREEN) if name == "users" else (GREEN_XL, GREEN) if name in ("listings", "bids", "transactions") else (AMBER_L, AMBER) if name in ("wallet_entries", "points_entries", "payment_intents") else ("#fff", MUTED)
        b += box(x, y, w, h, name, fill, stroke, 10, "700", tcolor="#fff" if name == "users" else INK)
    b += text(340, 348, "Green = trading core · Amber = append-only ledgers · White = supporting tables", 10, "middle", MUTED, italic=True)
    return svg(680, 358, b)


def d_bid_states():
    n = {"ACTIVE": (250, 60, 110, 44, "ACTIVE", GREEN_L, GREEN), "SUP": (30, 60, 130, 44, "SUPERSEDED", "#f1f1ec", MUTED), "REJ": (470, 10, 130, 44, "REJECTED", RED_L, RED),
         "ACC": (470, 110, 130, 44, "ACCEPTED", GREEN, GREEN), "VOID": (250, 140, 110, 44, "VOIDED", AMBER_L, AMBER)}
    n["ACC"] = (470, 110, 130, 44, "ACCEPTED", "#bcd9c3", GREEN)
    e = [("ACTIVE", "SUP", "buyer raises\n(new revision)", False), ("ACTIVE", "REJ", "farmer rejects /\nlot sold to another", False), ("ACTIVE", "ACC", "farmer accepts", False), ("ACTIVE", "VOID", "admin voids\n(reason)", False)]
    return states(n, e, 640, 200)


def d_listing_states():
    n = {"D": (6, 70, 84, 40, "DRAFT", "#f1f1ec", MUTED), "L": (160, 70, 84, 40, "LIVE", GREEN_L, GREEN), "E": (314, 70, 84, 40, "ENDED", AMBER_L, AMBER),
         "S": (520, 14, 100, 40, "SOLD", "#bcd9c3", GREEN), "U": (520, 126, 100, 40, "UNSOLD", "#f1f1ec", MUTED), "X": (150, 150, 120, 40, "CANCELLED", RED_L, RED)}
    e = [("D", "L", "publish", False), ("L", "E", "timer ends", False), ("E", "S", "accept\n≤ 24 h", False), ("E", "U", "no accept\nafter 24 h", False), ("L", "X", "before bids /\nadmin + reason", True), ("D", "X", "", True)]
    return states(n, e, 680, 200)


def d_txn_states():
    n = {"P": (6, 56, 122, 44, "PENDING_PAYMENT", AMBER_L, AMBER), "A": (196, 56, 84, 44, "PAID", GREEN_L, GREEN), "D": (350, 56, 104, 44, "DISPATCHED", GREEN_L, GREEN),
         "C": (524, 56, 124, 44, "COMPLETED", "#bcd9c3", GREEN), "X": (6, 150, 150, 40, "EXPIRED / CANCELLED", RED_L, RED), "R": (196, 150, 110, 40, "REFUNDED", RED_L, RED)}
    e = [("P", "A", "buyer pays", False), ("A", "D", "farmer\ndispatches", False), ("D", "C", "buyer confirms\ndelivery", False), ("P", "X", "24 h unpaid /\ncancel", True), ("A", "R", "cancel before\ndispatch", True)]
    return states(n, e, 680, 210)


def d_otp_seq():
    return sequence(["Farmer", "Browser", "API", "Database"], [
        (0, 1, "enter mobile, tap Get OTP", "->"), (1, 2, "POST /auth/otp/request", "->"), (2, 3, "supersede old codes · store HASH · expiry 5 min", "->"),
        (2, 1, "{simulated, demo_code, resend_after 20}", "-->"), (1, 0, "banner: Simulated OTP — no SMS + code", "-->"), (0, 1, "tap Fill code (or type 6 digits)", "->"),
        (1, 2, "POST /auth/otp/verify", "->"), (2, 3, "lock row · compare hash · attempts · used=true", "->"), (2, 3, "new number → create free farmer account", "note"),
        (2, 1, "{token (JWT), user, new}", "-->"), (1, 0, "dashboard (language kept)", "-->")], 660, 27)


def d_bid_seq():
    return sequence(["Buyer", "API", "Bidding service", "PostgreSQL"], [
        (0, 1, "POST /listings/{id}/bids", "->"), (1, 2, "place_bid()", "->"), (2, 3, "SELECT listing FOR UPDATE", "->"), (2, 3, "all other bids on this lot WAIT here", "note"),
        (2, 2, "rules: min price · qty · ladder +₹5 · own bid rises", "note"), (2, 3, "INSERT bid · supersede old · notify · bump seq", "->"), (1, 3, "COMMIT", "->"),
        (1, 0, "200 {bid}", "-->"), (1, 1, "after_commit: publish bid event", "note")], 660, 27)


def d_wallet_seq():
    return sequence(["Buyer", "API", "Sandbox simulator", "Ledger (DB)"], [
        (0, 1, "POST /wallet/topup {amount}", "->"), (1, 3, "create PaymentIntent (CREATED)", "->"), (0, 1, "tap Pay (sandbox)", "->"),
        (1, 2, "ask simulator to confirm", "->"), (2, 1, "callback + HMAC-SHA256(intent|status|amount)", "-->"), (1, 1, "verify signature + amount (else 400)", "note"),
        (1, 3, "wallet_post(idem key topup:id) → +₹ ledger row", "->"), (1, 1, "repeat callback → duplicate:true, nothing changes", "note"), (1, 0, "receipt TOPUP-… + balance", "-->")], 660, 27)


def d_agent():
    n = {"in": (6, 70, 92, 54, "Voice or text\n(any of 23\nlanguages)", GREEN_XL, GREEN), "n": (118, 70, 92, 54, "Normalise\ndigits, units\n(kg/qtl/ton)", AMBER_L, AMBER), "i": (230, 70, 92, 54, "Intent + crop\nmultilingual\nlexicons", AMBER_L, AMBER),
         "t": (342, 70, 92, 54, "Typed TOOL\n(backend code,\nowner-checked)", BLUE_L, BLUE), "a": (454, 70, 92, 54, "English template\n+ NUMBERS\nfrom the tool", BLUE_L, BLUE), "o": (566, 70, 100, 54, "Translate template\n(numbers kept)\n→ text + speech", GREEN_XL, GREEN),
         "c": (342, 150, 92, 40, "Write? needs\nCONFIRM tap", RED_L, RED)}
    e = [("in", "n", "", False), ("n", "i", "", False), ("i", "t", "", False), ("t", "a", "", False), ("a", "o", "", False), ("t", "c", "draft listing", True)]
    return states(n, e, 680, 200)


def d_i18n():
    n = {"s": (6, 40, 100, 50, "English UI strings\nt(\"…\") keys", GREEN_XL, GREEN), "e": (126, 40, 96, 50, "extract_strings.py\n(672 strings)", AMBER_L, AMBER), "m": (242, 40, 110, 50, "NLLB-200 (local)\nplaceholders\nprotected", BLUE_L, BLUE),
         "v": (372, 40, 100, 50, "Validate\n{n} intact?\nelse reject", RED_L, RED), "l": (492, 40, 90, 50, "locale JSON\n(per language)", GREEN_XL, GREEN), "r": (602, 40, 74, 50, "t() at\nruntime", AMBER_L, AMBER),
         "f": (372, 120, 150, 40, "No model (Bodo, Dogri, Konkani)\n→ labelled Hindi fallback", "#efe9fb", "#5b3fa0")}
    e = [("s", "e", "", False), ("e", "m", "", False), ("m", "v", "", False), ("v", "l", "", False), ("l", "r", "", False), ("v", "f", "", True)]
    return states(n, e, 680, 175, 10)


def d_pricenet():
    n = {"h": (6, 70, 100, 60, "Price history\n(real Agmarknet\nweekly series)", GREEN_XL, GREEN),
         "b1": (146, 8, 150, 38, "1 Seasonal-naive / ETS", AMBER_L, AMBER), "b2": (146, 58, 150, 38, "2 Ridge (lags + season)", AMBER_L, AMBER), "b3": (146, 108, 150, 38, "3 HistGradientBoosting", AMBER_L, AMBER), "b4": (146, 158, 150, 38, "4 Chronos-Bolt Tiny (zero-shot)", AMBER_L, AMBER),
         "m": (340, 78, 118, 60, "Meta-learner\nnon-negative\nweights (stacking)", BLUE_L, BLUE), "c": (490, 78, 100, 60, "Conformal band\nP10 · P50 · P90", BLUE_L, BLUE), "w": (612, 78, 62, 60, "Wait\nWise", GREEN, GREEN)}
    e = [("h", "b1", "", False), ("h", "b2", "", False), ("h", "b3", "", False), ("h", "b4", "", False), ("b1", "m", "", False), ("b2", "m", "", False), ("b3", "m", "", False), ("b4", "m", "", False), ("m", "c", "", False), ("c", "w", "", False)]
    s = states(n, e, 680, 206, 10)
    return s


def d_trustshield():
    n = {"f": (6, 70, 110, 60, "Features per\nbidder/lot:\nbidding ratio, early/\nlast bid, outbidding", GREEN_XL, GREEN),
         "a": (160, 8, 140, 36, "Isolation Forest", AMBER_L, AMBER), "b": (160, 58, 140, 36, "One-Class SVM", AMBER_L, AMBER), "c": (160, 108, 140, 36, "Local Outlier Factor", AMBER_L, AMBER), "d": (160, 158, 140, 36, "Gradient Boosting\n(trained on UCI labels)", AMBER_L, AMBER),
         "e": (344, 78, 120, 60, "Rank-average\nvote → risk\nscore 0–100", BLUE_L, BLUE), "r": (500, 30, 170, 44, "Admin risk queue\n+ plain explanation", GREEN_XL, GREEN), "t": (500, 110, 170, 44, "Bid-integrity badge\nfor the farmer", GREEN_XL, GREEN)}
    e = [("f", "a", "", False), ("f", "b", "", False), ("f", "c", "", False), ("f", "d", "", False), ("a", "e", "", False), ("b", "e", "", False), ("c", "e", "", False), ("d", "e", "", False), ("e", "r", "", False), ("e", "t", "", False)]
    return states(n, e, 680, 206, 10)


def d_pool():
    b = ""
    for i, (nm, kg) in enumerate([("Farmer A", "600 kg"), ("Farmer B", "900 kg"), ("Farmer C", "700 kg")]):
        b += box(10, 12 + i * 62, 120, 48, nm, GREEN_XL, GREEN, 11, "700", sub=kg + " tomato, within 12 km")
        b += arrow(130, 36 + i * 62, 220, 100, "", GREEN)
    b += box(220, 70, 140, 60, "POOL LOT\n2,200 kg\n(one truckload)", GREEN, GREEN, 12, "700", tcolor="#fff")
    b += arrow(360, 100, 440, 100, "one bid", GREEN)
    b += box(440, 70, 110, 60, "Buyer\n(wants volume)", AMBER_L, AMBER, 11, "700")
    b += arrow(550, 100, 580, 100, "", GREEN)
    b += box(580, 40, 94, 120, "Split by\nquantity ×\ngrade;\nshared\ntransport", BLUE_L, BLUE, 10, "600")
    return svg(680, 200, b)


def d_roadmap():
    items = [("Built & tested", GREEN, ["Bidding + FairDeal", "Wallet + points", "Store + company", "Agent + 23 languages", "Market + forecast", "Admin + audit", "Reports + OTP"]),
             ("New features (built)", GREEN, ["PriceNet ensemble", "WaitWise advisor", "TrustShield", "KrishiPool"]),
             ("Roadmap", BLUE, ["DemandBoard", "PassportQR", "Mandi Pulse map", "Real SMS + escrow"])]
    b = ""
    for i, (t, col, its) in enumerate(items):
        x = 6 + i * 226
        b += f'<rect x="{x}" y="6" width="214" height="{40 + len(its) * 22}" rx="10" fill="#fff" stroke="{col}" stroke-width="2"/>' + box(x, 6, 214, 30, t, col, col, 12, "700", rx=10, tcolor="#fff")
        for j, it in enumerate(its):
            b += text(x + 14, 58 + j * 22, "• " + it, 11, "start")
    return svg(680, 220, b)


def d_waitwise_card():
    b = box(6, 6, 668, 30, "WaitWise decision card  (ILLUSTRATION of the screen — numbers are examples)", GREEN, GREEN, 11, "700", tcolor="#fff")
    b += box(6, 46, 214, 150, "ACCEPT NOW", GREEN_XL, GREEN, 12, "700")
    b += text(113, 92, "₹2,240 / qtl", 18, "middle", GREEN, "700") + text(113, 112, "you keep (FairDeal net)", 10, "middle", MUTED)
    b += text(113, 140, "certain · money in 24 h", 10, "middle", INK) + text(113, 158, "no spoilage risk", 10, "middle", INK)
    b += box(232, 46, 242, 150, "WAIT 4 DAYS", AMBER_L, AMBER, 12, "700")
    b += text(353, 92, "₹2,310 expected", 17, "middle", "#8f5a0b", "700") + text(353, 110, "range ₹2,150 – ₹2,430 (P10–P90)", 10, "middle", MUTED)
    b += text(353, 134, "spoilage −4%   ·   rain risk Thu 60%", 10, "middle", INK) + text(353, 152, "chance it beats today's best bid: 38%", 10, "middle", INK)
    b += box(486, 46, 188, 150, "SUGGESTION", BLUE_L, BLUE, 12, "700")
    b += text(580, 92, "Accept the best bid,", 11, "middle", INK, "600") + text(580, 110, "or sell 60% now and", 11, "middle", INK, "600") + text(580, 128, "keep 40% for 4 days", 11, "middle", INK, "600")
    b += text(580, 160, "Estimate, not guaranteed", 9, "middle", MUTED, italic=True)
    return svg(680, 204, b)


def d_trust_card():
    b = box(6, 6, 668, 30, "TrustShield risk card  (ILLUSTRATION of the admin view — numbers are examples)", GREEN, GREEN, 11, "700", tcolor="#fff")
    for i, (nm, score, col, fill, reasons) in enumerate([("Buyer A", 12, GREEN, GREEN_XL, ["bids across 8 different sellers", "wins 4 of 9 lots it bids on", "bids at normal times"]),
                                                          ("Buyer B", 78, RED, RED_L, ["bids on 9 of 10 lots of ONE seller", "raises its own bid 5 times in a row", "goes silent in the last 10% of the auction", "wins 0 of 11 lots"])]):
        x = 6 + i * 340
        b += f'<rect x="{x}" y="46" width="328" height="150" rx="9" fill="{fill}" stroke="{col}" stroke-width="1.6"/>'
        b += text(x + 14, 68, nm, 13, "start", INK, "700") + text(x + 314, 68, f"risk {score}/100  ({'LOW' if score < 40 else 'HIGH'})", 12, "end", col, "700")
        b += f'<rect x="{x + 14}" y="78" width="300" height="9" rx="4" fill="#fff" stroke="{LINE}"/><rect x="{x + 14}" y="78" width="{3 * score}" height="9" rx="4" fill="{col}"/>'
        for j, r in enumerate(reasons):
            b += text(x + 16, 108 + j * 19, "• " + r, 10.5, "start", INK)
    return svg(680, 204, b)


def d_tests():
    return hbar("Automated tests (latest runs)", [("Backend unit + integration (pytest)", data.TESTS["backend_total"]), ("End-to-end browser (Playwright, last full run)", data.TESTS["e2e_full_run"]),
                                                  ("New end-to-end tests since then (OTP + switcher)", data.TESTS["e2e_new_since"]), ("Accessibility page scans (axe-core, 0 findings)", 36)], 660, 250, " tests/scans", [GREEN, BLUE, AMBER, "#5b3fa0"])


# ============================================================================ document
def build():
    fx_rows, insight = data.fairdeal_example()
    fm = data.forecast_metrics()
    cov = data.coverage()
    load = data.load("loadtest.json", {})
    eps = data.endpoints()
    parts = []

    # ---------------------------------------------------------------- cover
    parts.append(f'''<section class="cover"><div class="cv-top">AGRICONNECT AI</div>
<h1 class="cv-title">Study Guide</h1>
<p class="cv-sub">What we are building, how it works, and why — end to end</p>
<div class="cv-box"><p><b>An intelligent farmer-to-market direct trading and bidding platform</b></p>
<p>Live stock-market-style bidding · FairDeal net-income engine · multilingual voice agent · prepaid wallet · rewards · equipment store · market intelligence · admin &amp; reports</p></div>
<div class="cv-meta"><p>Covers the whole built system, including the new features (PriceNet ensemble, WaitWise, TrustShield, KrishiPool) and the security audit</p>
<p>Generated {datetime.now().strftime("%d %B %Y")} · All numbers in this guide come from the project's own code and test evidence</p>
<p class="cv-note">Repository: github.com/chaya-coder/Agriconnect</p></div></section>''')
    parts.append("@@TOC@@")

    # ---------------------------------------------------------------- how to use
    parts.append(chapter("How to use this guide", "A — UNDERSTAND"))
    parts.append(p("This guide is written so that someone who did <b>not</b> write the code can understand the whole project well enough to explain it, demo it and defend it in a viva. It answers three questions for every feature: <b>what</b> it is, <b>how</b> it works inside, and <b>why</b> it was built that way."))
    parts.append(h2("Suggested reading order"))
    parts.append(table(["If you have…", "Read"], [["10 minutes", "Chapter 1 (big picture) and Chapter 13 (cheat sheet)"], ["1 hour", "Chapters 1–6 (concepts, architecture, data model, core flows)"],
                                                  ["An evening", "Everything, then rehearse Chapter 11 (demo) and Chapter 12 (viva questions)"], ["Before the viva", "Chapter 12 out loud, plus the callout boxes marked <b>Viva tip</b>"]], widths=["28%", "72%"]))
    parts.append(h2("Boxes you will see"))
    parts.append(callout("why", "Explains the reasoning behind a design choice — the part examiners love to ask about."))
    parts.append(callout("remember", "A fact or number worth memorising."))
    parts.append(callout("viva", "A likely question and a short, honest answer."))
    parts.append(callout("warn", "A limitation or a simulated part. Say these out loud; honesty earns trust."))
    parts.append(h2("One-paragraph summary"))
    parts.append(p("AgriConnect AI lets a farmer list a crop for free, lets verified buyers compete for it in a <b>live bidding room</b>, and shows the farmer what each bid <b>really leaves in their pocket</b> after transport and handling (<b>FairDeal</b>). A multilingual voice-capable agent (<b>KrishiSathi</b>) explains prices and guides the farmer, buyers pay from a prepaid <b>wallet</b>, farmers earn <b>reward points</b> redeemable in an <b>equipment store</b>, and a <b>market intelligence</b> dashboard compares prices and forecasts. An <b>admin</b> console keeps the marketplace honest. Everything runs on free, open-source tools; there is no payment gateway and no paid service anywhere."))
    parts.append("</section>")

    # ---------------------------------------------------------------- winning features (front of the guide)
    parts.append(chapter("The winning features at a glance"))
    parts.append(p("If a judge gives you two minutes, these are the ideas to lead with. Each one answers a question a farmer or buyer actually has, and each is backed by tests or a tested design. <b>Status</b> says plainly whether it is built (✔). All six are built and tested; measured results are on each feature page."))
    parts.append(table(["#", "Feature", "The question it answers", "How it works in one line", "Status"], [
        ["1", "<b>FairDeal</b>", "“Which bid leaves <i>me</i> the most money?”", "Net = price × qty − transport − handling; ranks by what the farmer keeps and flags price reversals", "✔ built, tested"],
        ["2", "<b>WaitWise + PriceNet</b>", "“Should I accept this bid or wait?”", "Our own 4-algorithm price-range model + spoilage + rain risk + bid momentum → accept / wait / sell 60% now", "✔ built, tested"],
        ["3", "<b>TrustShield</b>", "“Is this bid real? Can I trust this buyer?”", "4 detectors vote on shill-bidding patterns; admin gets explained risk scores; users earn trust scores", "✔ built, tested"],
        ["4", "<b>KrishiPool</b>", "“I only have 600 kg — can I still get a bulk-buyer price?”", "Nearby farmers pool lots into one truckload bid; proceeds split by quantity × grade; transport shared", "✔ built, tested"],
        ["5", "<b>KrishiSathi voice agent</b>", "“Explain this to me in my language.”", "Speech or text in 23 languages → typed backend tools → answer with numbers kept exact; never acts without a confirm tap", "✔ built, tested"],
        ["6", "<b>Integrity engine</b>", "“Can two people win the same bid? Can money vanish?”", "Row locks, unique indexes, append-only ledgers, signed callbacks, idempotency keys — proved by concurrency tests", "✔ built, tested"]], widths=["4%", "17%", "25%", "42%", "12%"]))
    parts.append(callout("remember", "<b>The story in one breath:</b> live bidding finds the price → <b>FairDeal</b> shows what each bid really leaves → <b>WaitWise</b> says accept or wait → <b>KrishiPool</b> gives small farmers truck-scale power → <b>TrustShield</b> makes both sides trust the deal → <b>KrishiSathi</b> explains it all in their own language. Not just <i>who pays most</i>, but the <i>best decision, for both sides, with proof</i>."))
    parts.append(callout("viva", "<i>“What is unique about your project?”</i> — I would not say ‘nobody has done it’. I would say: we combine four things I did not find together in the products I reviewed — a net-income comparison per bid, a perishability-aware accept-or-wait advisor, an explainable bid-integrity score, and neighbour pooling — all free, local and tested, with honest labels on what is simulated."))
    parts.append("</section>")

    # ---- spread 1: FairDeal
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 1 · ✔ BUILT</div><h1 id="w1">FairDeal — what each bid really leaves you</h1>')
    TOC.append((2, "w1", "FairDeal — what each bid really leaves you"))
    parts.append(callout("remember", "<b>30-second pitch:</b> Every other screen shows the farmer prices. FairDeal shows the farmer <i>outcomes</i>. It subtracts transport and handling from each bid and ranks by what the farmer keeps per quintal — so a ₹2,250 pickup bid can beat a ₹2,400 delivery bid."))
    parts.append(h3("How it functions"))
    parts.append(ol(["Buyers bid with a <b>delivery term</b>: buyer picks up (transport = 0) or farmer delivers.", "For deliveries the backend computes the straight-line distance between the farmer's and buyer's coordinates and multiplies by an editable rate (default ₹1.50 per quintal per km).", "It subtracts handling (₹10 per quintal) and any other costs the farmer declares.",
                     "It ranks bids by <b>net per quintal</b>, shows total net, and the kilograms left unsold when a bid is for part of the lot.", "If the best-net bid is not the highest-price bid it flags a <b>price reversal</b> with a plain sentence.", "The farmer can change the rate, handling and other costs as a <b>what-if</b> — nothing is saved and no bid changes. Everything is labelled <i>Estimate</i>."]))
    parts.append(fig(vbar("Same four bids: price vs what the farmer keeps (₹ per quintal)", [r["buyer"].split()[0] for r in fx_rows], [[float(r["price"]) for r in fx_rows], [float(r["net_per_qtl"]) for r in fx_rows]], ["Bid price", "Farmer keeps (net)"], 660, 240,
                          note="Computed by the real fairdeal.rank() — see Chapter 8 for the full table."), "The tallest price bar is not the tallest ‘keeps’ bar."))
    parts.append(h3("Why it wins"))
    parts.append(ul(["It answers the farmer's real question (“how much do I keep?”) instead of the platform's question (“who bid highest?”).", "Tested: pickup=0 transport, reversal detection, what-if changes the ranking, partial-quantity bids.", "The agent only <i>explains</i> FairDeal; one source of truth means the screen, the agent and the tests never disagree."]))
    parts.append("</section>")

    # ---- spread 2: WaitWise + PriceNet
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 2 · ✔ BUILT</div><h1 id="w2">WaitWise + PriceNet — accept now or wait?</h1>')
    TOC.append((2, "w2", "WaitWise + PriceNet — accept now or wait?"))
    parts.append(callout("remember", "<b>30-second pitch:</b> The hardest moment for a farmer is a bid on the table and a perishable crop in the shed. WaitWise compares <i>accept now</i> with <i>wait a few days</i> using our own price-range model, spoilage and the rain forecast — and says what to do, with honest uncertainty."))
    parts.append(h3("How it functions"))
    parts.append(ol(["<b>PriceNet</b> (our own model) forecasts the price <i>range</i> for the next days. Different algorithms predict independently: persistence, damped ETS, Ridge, gradient boosting, and Chronos-Bolt Tiny (a pretrained time-series model run as a separate local service).", "A <b>meta-learner</b> (non-negative least squares, shrunk halfway towards equal weights so it cannot over-fit) learns from past out-of-sample errors how much to trust each algorithm for each crop. A <b>persistence</b> member (“same as last week”) is included because it is hard to beat. <b>Conformal prediction</b> turns past errors into a P10–P50–P90 range.",
                     "<b>WaitWise</b> converts each day of waiting into expected money: forecast price × (1 − spoilage) − storage, adjusted for <b>rain risk</b> from the free Open-Meteo forecast and for how quickly good bids have been arriving.", "A farmer <b>urgency</b> slider (“I need cash”) shifts the advice; risk-averse sellers are told to <b>sell in pieces</b> (e.g. 60% now).", "Output: <i>accept now</i>, <i>wait N days</i> or <i>sell part now</i>, with the expected gain, the range and the chance that waiting beats today's best bid."]))
    parts.append(fig(d_pricenet(), "PriceNet: four algorithms → learned weights → honest range → WaitWise."))
    parts.append(fig(d_waitwise_card(), "What the farmer sees (illustration; real numbers come from the model)."))
    parts.append(callout("remember", "<b>Measured on real data (historical Agmarknet 2012–2016, 8 crop/market series, time-ordered folds):</b> the ensemble beat the naive baseline in <b>6 of 8</b> series; mean MAE 34.27 vs 34.72 for naive (a small gain, honestly reported); the P10–P90 band covered <b>70%</b> of actual prices (nominal 80%, so the band is slightly narrow). Where the ensemble does not beat the baseline, the screen shows the baseline."))
    parts.append(h3("Why it wins"))
    parts.append(ul(["Selling is an irreversible decision under uncertainty — research frames it as optimal stopping and finds risk-averse sellers do better selling in pieces. Existing tools are grain-focused; we add perishability and weather.", "<b>Honesty built in:</b> evaluated with time-ordered validation against a naive baseline on real Agmarknet prices; if PriceNet does not win, the screen shows the baseline and says so.", "All free: Chronos-Bolt Tiny (Apache-2.0, ~35 MB, runs on CPU), Open-Meteo (no key), CEDA price history (open data)."]))
    parts.append("</section>")

    # ---- spread 3: TrustShield
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 3 · ✔ BUILT</div><h1 id="w3">TrustShield — can we trust this bid and this buyer?</h1>')
    TOC.append((2, "w3", "TrustShield — can we trust this bid and this buyer?"))
    parts.append(callout("remember", "<b>30-second pitch:</b> Shill bidding — fake bids that push the price up — is the most common and hardest auction fraud. TrustShield combines four detectors into one explainable risk score, so the admin sees <i>why</i> something looks suspicious and the farmer sees a simple badge."))
    parts.append(h3("How it functions"))
    parts.append(ol(["From each buyer's bid history we compute three features that the UCI dataset provides and research supports: <b>bidder tendency</b> (bids for one seller), <b>bidding ratio</b> and <b>successive outbidding</b> (bidding against oneself).", "Four algorithms score each buyer: <b>Isolation Forest</b>, <b>One-Class SVM</b> and <b>Local Outlier Factor</b> (unsupervised: they find the unusual) plus a <b>gradient-boosting classifier trained on the public UCI Shill Bidding dataset</b> (6,321 labelled records).",
                     "Their scores are combined by a <b>logistic stacker</b> into one <b>0–100 risk score</b> (a plain average diluted the good detectors, so we learn the weights); the threshold is calibrated on held-out data and precision and recall are reported honestly. A flag needs at least 2 bids and always shows a reason.", "The admin sees a <b>risk queue</b> with plain reasons; the farmer sees a ‘bid integrity’ badge; the admin can void a bid with a recorded reason (already built).", "Separately, buyers and farmers earn a <b>Trust Score</b> from payment speed, ‘as described’ confirmations and cancellations."]))
    parts.append(fig(d_trustshield(), "TrustShield: four detectors vote."))
    parts.append(fig(d_trust_card(), "What the admin sees (illustration)."))
    parts.append(callout("remember", "<b>Measured on the public UCI Shill Bidding dataset (6321 records, 807 auctions, held out by auction, 5 splits averaged):</b> the stacked ensemble reached ROC-AUC 0.993, precision 0.82 and recall 0.92; the gradient-boosting detector alone reached ROC-AUC 0.996. Our demo data is synthetic, so these numbers come from the UCI data, not from the demo. TrustShield <b>flags, never accuses</b>."))
    parts.append(h3("Why it wins"))
    parts.append(ul(["It turns the judge's classic question — “how do you stop shill bids?” — into working, explainable code.", "Different algorithms catch different patterns; voting is more robust than one detector.", "It <b>flags, never accuses</b>; real deployments still need KYC. Our demo data is synthetic, so accuracy claims rest on the UCI dataset."]))
    parts.append("</section>")

    # ---- spread 4: KrishiPool
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 4 · ✔ BUILT</div><h1 id="w4">KrishiPool — small farmers, truckload power</h1>')
    TOC.append((2, "w4", "KrishiPool — small farmers, truckload power"))
    parts.append(callout("remember", "<b>30-second pitch:</b> Most farmers are small; most serious buyers want volume. KrishiPool lets nearby farmers with the same crop pool their lots into one truckload bid and splits the money fairly — no formal FPO registration needed."))
    parts.append(h3("How it functions"))
    parts.append(ol(["A farmer opens a pool for a crop; nearby farmers with the <b>same crop</b> within <b>75 km</b> (straight-line estimate) can join. A pool needs <b>1,500 kg</b> (one truckload) before it can be listed.", "<b>Each farmer joins explicitly on screen</b> — nobody is pooled silently. The pooled lot uses the <b>lowest declared grade</b> and the <b>highest member minimum price</b>, so nobody is forced below their own floor.", "The pool becomes one live lot. Buyers see the total quantity and bid once.",
                     "On acceptance the amount is split by <b>quantity × grade factor</b> (A 1.00, B 0.95, C 0.90) with largest-remainder rounding so the shares add up to the paisa. Transport is shared, so each member's FairDeal net is shown.", "Every member gets their own statement and points; the audit trail records the pool."]))
    parts.append(fig(d_pool(), "Three small lots become one truckload bid; proceeds are split by quantity × grade."))
    parts.append(h3("Why it wins"))
    parts.append(ul(["It solves a real structural problem: small lots cannot fill a truck. Evidence: in one Guntur chilli study FPO members got ~2% higher prices and ~39% higher income (two FPOs only — modest, not magic).", "Ad-hoc and instant, unlike a formal FPO.", "Honest limits: quality differences and disputes need rules; we use the lowest declared grade or a grade-weighted split."]))
    parts.append("</section>")

    # ---- spread 5: agent
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 5 · ✔ BUILT</div><h1 id="w5">KrishiSathi — a voice agent that cannot lie about money</h1>')
    TOC.append((2, "w5", "KrishiSathi — a voice agent that cannot lie about money"))
    parts.append(callout("remember", "<b>30-second pitch:</b> A farmer speaks or types in their own language and gets prices, market advice, the best bid and a drafted listing. The agent <i>explains</i>; backend tools <i>calculate</i>; and nothing is published, bid, accepted or paid without an on-screen confirmation."))
    parts.append(h3("How it functions"))
    parts.append(ol(["Speech (browser, free) or typed text in any of 23 languages is normalised — Indian digits and units (kg, quintal, ton) are converted.", "Multilingual keyword lexicons find the <b>intent</b> and the <b>crop</b>; a local Ollama model can optionally translate what the lexicons miss — the agent works without any LLM.", "A <b>typed tool</b> runs in backend code with owner checks (the best-bid tool can only read the farmer's own lots).",
                     "The answer is an <b>English template plus the numbers returned by the tool</b>; the UI translates the template with the same locale files and inserts the numbers unchanged.", "For a listing draft the agent returns a <b>signed, 15-minute, user-bound token</b>; only the on-screen ‘Confirm &amp; publish’ button can use it.", "Speech out uses browser voices (English, Hindi) or a local MMS-TTS model (Kannada), otherwise shows text with a notice."]))
    parts.append(fig(d_agent(), "The agent never calculates by itself."))
    parts.append(h3("Why it wins"))
    parts.append(ul(["The main risk of an AI assistant — inventing numbers — is removed by design. 34 agent tests include prompt-injection attempts, wrong units and unauthorised requests.", "Voice-first for farmers who are uncomfortable typing; typing always works.", "Honest voice coverage: all 22 languages are selectable; speech support varies by browser and we say so."]))
    parts.append("</section>")

    # ---- spread 6: integrity engine
    parts.append(f'<section class="chapter"><div class="chno">WINNING FEATURE 6 · ✔ BUILT</div><h1 id="w6">The integrity engine — money and fairness you can prove</h1>')
    TOC.append((2, "w6", "The integrity engine — money and fairness you can prove"))
    parts.append(callout("remember", "<b>30-second pitch:</b> A bidding platform is only worth using if it is fair. Ours lets the <i>database</i> decide the hard parts, and we proved it with concurrency tests — 400 simultaneous bids, 8 simultaneous OTP checks, double accepts and duplicate payment callbacks."))
    parts.append(h3("How it functions"))
    parts.append(ul(["<b>One transaction per action</b> with a row lock on the listing: bids, accepts and the closing timer queue up instead of racing.", "<b>Partial unique indexes</b>: one ACTIVE bid per buyer and term; one ACCEPTED bid per listing — a double accept is physically impossible.", "<b>Append-only ledgers</b> for wallet and points with idempotency keys: balance = sum of rows; a repeated request changes nothing.",
                     "<b>Signed callbacks</b>: top-ups are credited only if an HMAC-SHA256 signature and the amount match; duplicates are ignored.", "<b>Events after commit</b>: nobody is shown a bid that was rolled back; clients refetch after a gap or reconnect."]))
    parts.append(fig(d_request(), "Everything between the router and COMMIT is one database transaction; events fire only after it succeeds."))
    parts.append(callout("remember", "Result of the stress test: 400 concurrent bids → 118 accepted, 282 correctly rejected by the ladder rule, <b>0 server errors</b>, exactly one active bid per buyer afterwards."))
    parts.append("</section>")

    # ---------------------------------------------------------------- big picture
    parts.append(chapter("The big picture"))
    parts.append(h2("The problem"))
    parts.append(p("Indian farmers often sell through intermediaries and commission agents, so the price the consumer pays and the price the farmer receives differ. Farmers also struggle to find buyers, to see real-time demand and prices, to negotiate fairly, to buy equipment affordably, and to use digital platforms in their own language. The problem statement (CS&amp;E, JNNCE) asks for a platform that removes unnecessary intermediaries through transparent, competitive, stock-market-style bidding, guided by an AI agent in all 22 scheduled Indian languages."))
    parts.append(h2("Who uses the platform"))
    parts.append(fig(d_ecosystem(), "The four roles and how they interact with the platform."))
    parts.append(table(["Role", "What they do", "What they cannot do"], [
        ["Farmer", "Registers free with mobile + OTP, lists crops, accepts or rejects bids, earns points, shops in the store, asks the agent", "Cannot see rival buyers' wallets; cannot have a wallet (wallet is buyers-only)"],
        ["Buyer (retailer, wholesaler, company, consumer)", "Registers with email, is admin-verified, bids live, pays from a prepaid wallet, buys from the store", "Cannot bid or chat until verified; cannot bid on a lot's price below the farmer's minimum; cannot withdraw a bid"],
        ["Company", "Lists products, creates sponsored offers and discounts, tracks orders and point redemptions", "Cannot publish until admin-verified"],
        ["Admin", "Verifies users, hides listings, voids bids, cancels/refunds transactions, reads the audit log", "Cannot be impersonated; every action is logged with a reason"]], widths=["20%", "45%", "35%"]))
    parts.append(h2("The hero idea: FairDeal"))
    parts.append(p("<b>The highest bid is not always the best deal.</b> A buyer offering ₹2,400 per quintal who needs the farmer to deliver 460 km away can leave the farmer <i>less</i> than a nearby buyer offering ₹2,250 who picks the produce up himself. FairDeal computes <code>net = price × quantity − transport − handling − other costs</code> for every bid and ranks by <b>net per quintal</b>, flagging any <b>price reversal</b>."))
    parts.append(callout("viva", "<i>“Why is FairDeal your main feature?”</i> — Because price discovery alone is not the farmer's real question. The real question is “how much will I keep?”. Most apps show prices; FairDeal shows outcomes. The backend calculates it and the agent only explains it, so the numbers can never disagree between screens."))
    parts.append(h2("Design principles we followed"))
    parts.append(ul(["<b>Honest by default</b> — simulated parts (OTP, payments, market prices) are labelled on screen; estimates are called estimates.", "<b>Free everywhere</b> — no paid API, no payment gateway; local open-source models.", "<b>The database decides</b> — money, ordering and uniqueness are enforced with transactions, row locks and constraints, not just UI checks.",
                     "<b>Farmer-first UX</b> — 360 px phones, large touch targets, one main action per screen, a microphone always visible, plain language.", "<b>Test-driven</b> — rules are specified as tests first (ladders, wallet, refunds, concurrency) and the browser flows are tested end to end."]))
    parts.append("</section>")

    # ---------------------------------------------------------------- glossary
    parts.append(chapter("Key concepts and glossary"))
    parts.append(table(["Term", "Meaning in this project"], [
        ["Quintal (qtl)", "100 kg. Prices are quoted per quintal; quantities are stored in kg."], ["Modal price", "The most common trading price in a market on a day (not an average). Agmarknet reports min, max and modal."],
        ["Mandi / APMC", "A regulated wholesale agricultural market."], ["Bid ladder", "The ascending sequence of bids. Each delivery term (buyer pickup / farmer delivers) has its own ladder; a new bid must beat the top bid of its term by at least ₹5/qtl."],
        ["Revision", "A buyer's raised bid. The old bid becomes SUPERSEDED, the new one is ACTIVE. Prices only go up; bids cannot be withdrawn."], ["Anti-sniping", "A bid in the last 60 seconds resets the clock to 60 s (at most 5 times) so nobody wins by bidding at the last instant."],
        ["Price reversal", "When the best-net bid is not the highest-price bid."], ["Net per quintal", "Price − transport − handling − other costs, per quintal. FairDeal's ranking key."], ["Ledger (append-only)", "A table where rows are only ever added, never edited. Balance = sum of rows. Used for wallet and points."],
        ["Idempotency key", "A unique key stored with a money action so repeating the same request cannot apply it twice."], ["Row lock", "SELECT … FOR UPDATE: other transactions wanting the same row wait. Used so two people cannot win the same bid."],
        ["Partial unique index", "A uniqueness rule that applies only to some rows (e.g. one ACCEPTED bid per listing)."], ["JWT", "A signed login token the browser sends with each request (valid 7 days)."], ["scrypt", "A slow password-hashing function used for buyer/company/admin passwords."],
        ["HMAC signature", "A keyed hash that proves a payment callback came from the simulator and was not altered."], ["WebSocket", "A persistent connection used to push live bid updates without reloading."], ["i18n", "Internationalisation: showing the interface in many languages. Keys are the English strings."],
        ["NLLB-200", "Meta's open translation model we run locally to machine-translate the UI (labelled unreviewed)."], ["Conformal prediction", "A way to turn forecast errors into an honest range (used in PriceNet)."], ["Stacking / ensemble", "Combining several models and learning how much to trust each (used in PriceNet and TrustShield)."],
        ["Time-ordered validation", "Testing a forecast only on data that comes after the training period — never shuffled."], ["Baseline", "The simple model every ML model must beat (here: ‘last price carried forward’)."], ["Axe-core", "An automated accessibility checker (WCAG 2)."]], widths=["24%", "76%"]))
    parts.append("</section>")

    # ---------------------------------------------------------------- requirements map
    parts.append(chapter("Requirements and where they live in the code"))
    parts.append(p("The problem statement defines nine modules (M1–M9), an admin dashboard and thirteen deliverables. This table maps each to the screens, API and code that implement it."))
    parts.append(table(["Module", "What it requires", "Screens", "Backend", "State"], [
        ["M1 Registration", "Mobile + OTP, free, language, profile, dashboard", "/register /login /profile /dashboard", "routes_core.py (OTP), models.User", "Built"],
        ["M2 Marketplace", "Listings with photos, quality, prices, search, buyer verification, chat", "/listings /listings/new /listings/[id]", "routes_core.py, routes_upload.py", "Built"],
        ["M3 Live bidding", "Ladders, raise, accept/reject, history, chart, notifications", "/listings/[id]", "bidding.py, transactions.py, WebSocket hub", "Built"],
        ["FairDeal (hero)", "Net per quintal ranking", "FairDeal panel", "fairdeal.py", "Built"],
        ["M4 Agent", "Prices, markets, best bid, drafts, points, offers", "/agent", "agent.py, routes_agent.py", "Built"],
        ["M5 Multilingual voice", "22 languages + English, voice in/out", "language menu, /agent", "frontend i18n + speech.ts, tts/service.py", "Built (limits in Ch. 9)"],
        ["M6 Rewards", "Points, redemption, loyalty credits not cash", "/rewards", "core.py points ledger", "Built"],
        ["M7 Equipment store", "Products, offers, compare ≤3, checkout, tracking, company UI", "/store /store/orders /company", "routes_store.py", "Built"],
        ["M8 Market intelligence", "Prices, history, demand, forecast vs baseline", "/market", "routes_market.py, forecast.py", "Built (demo seed plus a real Agmarknet 2012–16 evaluation)"],
        ["M9 Buyer wallet", "Top-up (sandbox), history, receipts, refunds, signed callbacks", "/wallet", "routes_wallet.py, core.py ledger", "Built"],
        ["Admin", "Users, listings, bids, transactions, audit", "/admin", "routes_admin.py", "Built"],
        ["Reports", "Graphs on every dashboard, printable report", "dashboards, /reports", "routes_analytics.py", "Built"],
        ["Demo tools", "One-click profile switcher, rich demo dataset", "header button, /login", "routes_dev.py, demo_data.py", "Built (demo mode only)"],
        ["PriceNet + WaitWise", "Own price-forecast ensemble; ‘accept now or wait?’", "bidding room, /market", "pricenet.py, waitwise.py", "Built"], ["TrustShield", "Shill/collusion detection ensemble; trust scores", "admin, bidding room", "trustshield.py", "Built"], ["KrishiPool", "Pool nearby farmers into truckload bids", "/pools", "pools.py, routes_pool.py", "Built"]],
        widths=["15%", "27%", "20%", "26%", "12%"]))
    parts.append(p("The thirteen deliverables map as: 1–2 → M1, M2; 3 → buyer dashboard + M9; 4 → M2; 5–6 → M3; 7 → M4; 8 → M5; 9 → M6; 10–11 → M7; 12 → M8; 13 → Admin."))
    parts.append("</section>")

    # ---------------------------------------------------------------- architecture
    parts.append(chapter("System architecture", "B — HOW IT IS BUILT"))
    parts.append(h2("Layers"))
    parts.append(fig(d_layers(), "The five layers. Each layer only talks to the one below it; the database is the single source of truth."))
    parts.append(p("This is a <b>modular monolith</b>: one backend process with clearly separated modules, not a swarm of micro-services. That keeps the demo simple, makes database transactions straightforward, and still allows each module to be tested in isolation."))
    parts.append(callout("why", "Micro-services would force distributed transactions for bids and payments. A single database transaction per action is far easier to make correct. The optional local AI services (translation, Kannada voice) are separate processes only because they need heavy ML libraries."))
    parts.append(h2("Technology stack and why each piece"))
    parts.append(table(["Layer", "Tool", "Why this and not something else"], [
        ["Frontend framework", "Next.js 16 + React 19 + TypeScript", "Mature, fast, type-safe; client-driven pages suit live bidding. TypeScript catches mistakes before runtime."], ["Styling", "Tailwind CSS v4", "One consistent design system (colour, spacing, radii) with tiny CSS; easy to keep 360 px layouts tidy."],
        ["Charts", "Chart.js (react-chartjs-2)", "Free, accessible with text alternatives, enough for line/bar/doughnut."], ["Backend", "FastAPI (Python)", "Automatic validation and OpenAPI docs; Python is the language of the ML we use."], ["ORM + migrations", "SQLAlchemy 2 + Alembic", "Explicit transactions and locks; versioned schema."],
        ["Database", "PostgreSQL 16", "Row locks, partial unique indexes and exact NUMERIC money — the features that make bidding correct."], ["Auth", "JWT (PyJWT) + scrypt", "Stateless tokens; slow hashing for passwords. No third-party auth service (free)."], ["Realtime", "WebSockets", "Push bid updates instantly; sequence numbers let clients detect gaps."],
        ["Forecast", "scikit-learn (Ridge)", "Small, explainable, CPU-only; validated against a naive baseline."], ["Translation", "Meta NLLB-200 (local)", "Open model covering 19 of 22 scheduled languages; no API key or cost."], ["Voice out", "Browser voices + MMS-TTS (Kannada)", "Chrome has no Kannada voice on this PC, so a free local model fills the gap."],
        ["Voice in", "Web Speech API", "Free and in the browser; coverage varies, so typing always works."], ["Testing", "pytest · Playwright · axe-core · autocannon", "Backend rules, real-browser flows, accessibility and load — all free."]], widths=["17%", "28%", "55%"]))
    parts.append(h2("Life of one request"))
    parts.append(fig(d_request(), "What happens when the farmer taps ‘Accept this bid’. Everything between the router and COMMIT is one database transaction."))
    parts.append(h2("Folder map"))
    parts.append(code("""E:\\Agriconnect
├── backend/
│   ├── app/            models.py  core.py (auth, ledgers, hub)  bidding.py  transactions.py
│   │                   fairdeal.py  forecast.py  agent.py  routes_*.py  main.py
│   ├── alembic/        versioned database migrations
│   ├── tests/          pytest: rules, ledgers, concurrency, OTP, agent, analytics, demo data
│   ├── seed.py  demo_data.py   minimal seed + rich 30-day demo dataset
├── frontend/
│   ├── src/app/        pages (dashboard, listings, wallet, store, market, agent, admin, reports…)
│   ├── src/components/ Shell, FairDeal, Charts, Insights, DemoSwitcher, AuthFlows…
│   ├── src/lib/        api.ts  auth.tsx  i18n.tsx  langs.ts  speech.ts
│   ├── src/locales/    23 language files (+ coverage, overrides)
│   └── e2e/            Playwright end-to-end suites
├── tts/service.py      local Kannada text-to-speech service
├── scripts/            translation, evidence reports, load test, audits, this guide
└── docs/               API, explain-per-flow, demo script, Q&A, evidence, screenshots"""))
    parts.append("</section>")

    # ---------------------------------------------------------------- data model
    parts.append(chapter("Data model"))
    parts.append(fig(d_er(), "The 16 tables and their relationships. The trading core (green) is surrounded by append-only ledgers (amber) and supporting tables."))
    parts.append(h2("Constraints that protect the business rules"))
    parts.append(p("Good schemas make bad states impossible. These constraints are the quiet heroes of the project:"))
    parts.append(table(["Constraint", "What it guarantees", "Where"], [
        ["Partial unique index <code>one_active_bid_per_buyer_listing_term</code>", "A buyer has at most one ACTIVE bid per lot and delivery term (a raise supersedes the old bid)", "bids"],
        ["Partial unique index <code>one_accepted_bid_per_listing</code>", "A lot can be accepted only once — a double accept is impossible", "bids"], ["UNIQUE(listing_id) and UNIQUE(bid_id)", "One transaction per listing and per accepted bid", "transactions"],
        ["UNIQUE idempotency key", "A wallet action applied twice has no effect (e.g. duplicate payment callback)", "wallet_entries"], ["UNIQUE(user_id, kind, ref)", "A reward point can be granted only once per event", "points_entries"],
        ["CHECK (quantity &gt; 0, price &gt; 0)", "No zero or negative lots or bids", "listings, bids"], ["NUMERIC(14,2)", "Exact money arithmetic — no floating-point rounding errors", "all money columns"],
        ["Append-only ledgers", "Wallet and points history can be audited; balance = sum of rows", "wallet_entries, points_entries"]], widths=["38%", "47%", "15%"]))
    parts.append(callout("why", "We enforce rules in the database <i>and</i> in the service layer. The service gives friendly error messages; the database is the last line of defence if two requests race."))
    parts.append(h2("Money and points are ledgers"))
    parts.append(p("A wallet balance is never stored as a number that gets overwritten. Every top-up, payment and refund is a new row with a signed amount and a <code>balance_after</code>. The balance is the sum of the rows, so history can always be reconciled — an automated test checks that the sum of the ledger equals the displayed balance and that no balance is ever negative."))
    parts.append("</section>")

    # ---------------------------------------------------------------- flows 1
    parts.append(chapter("Core flows, part 1: sign-in, listing and bidding"))
    parts.append(h2("6.1  OTP sign-in and sign-up (simulated delivery)"))
    parts.append(p("Farmers use <b>one screen</b> for both signing in and signing up: mobile number → Get OTP → code. A verified new number creates a free account automatically; a known number simply signs in."))
    parts.append(fig(d_otp_seq(), "OTP sequence. The only simulated part is delivery: the code is shown on screen because no SMS service is used."))
    parts.append(table(["Case", "Behaviour"], [
        ["Phone formats", "‘98765 43210’, ‘+91 98765-43210’, ‘09876543210’, ‘919876543210’ all become 9876543210; numbers must start with 6–9"], ["Code storage", "Only a salted SHA-256 hash is stored; compared in constant time"], ["Expiry / tries", "5 minutes; 5 wrong tries lock that code"],
        ["Resend", "20 s cooldown; max 5 codes per 10 minutes; a new code kills all older ones"], ["Replay", "A used code is rejected (‘already used’)"], ["Clear errors", "not_requested · expired · already_used · locked · wrong (with tries left) · wrong_role · suspended · cooldown"],
        ["Wrong role", "A buyer's or company's number cannot use the farmer OTP; the screen points them to email login"], ["Race", "Eight simultaneous verifies of the same code create exactly one session and one account (tested)"], ["Production", "Set OTP_SHOW_CODE=0 and call an SMS gateway in <code>deliver_otp()</code>; nothing else changes"]], widths=["22%", "78%"]))
    parts.append(callout("warn", "The OTP provider is <b>simulated</b>: no SMS is sent. Say this plainly in the demo — the banner on screen already says so."))
    parts.append(callout("viva", "<i>“Why show the code on screen?”</i> — A free build cannot send real SMS. Showing a clearly labelled demo code lets the real logic (hashing, expiry, attempts, single use) run and be tested end to end. A production system would replace one function and hide the code."))
    parts.append(h2("6.2  Listing a crop"))
    parts.append(p("The farmer enters crop, quantity (kg), grade A/B/C (self-declared), harvest date, expected price and a secret minimum price per quintal, plus up to four photos. The minimum price is hidden from buyers and blocks any lower bid. Publishing moves the listing to LIVE with an end time and awards listing points (capped daily)."))
    parts.append(fig(d_listing_states(), "Listing life-cycle. Leftover quantity after a partial sale can be listed again as a new lot."))
    parts.append(h2("6.3  The bidding engine"))
    parts.append(p("Every bid runs in one database transaction that first <b>locks the listing row</b>. That single decision serialises all activity on a lot — bids, accepts and the closing timer — so two clients can never both win."))
    parts.append(fig(d_bid_seq(), "A bid is checked and stored while holding the listing lock; the broadcast happens only after COMMIT."))
    parts.append(table(["Rule", "Detail"], [["Minimum", "Bid price ≥ the farmer's minimum acceptable price"], ["Quantity", "0 < quantity ≤ lot size (partial bids allowed)"], ["Ladder per term", "Pickup and Delivery are separate ladders; must beat the term's top bid by ≥ ₹5/qtl"],
                                         ["Raise", "A buyer can only raise their own bid (price only goes up); the old bid is superseded and kept in history"], ["Own lot", "A user cannot bid on their own listing"], ["Verification", "Unverified buyers cannot bid or chat"], ["Anti-sniping", "Bid in the last 60 s → clock resets to 60 s, at most 5 times"], ["Notifications", "Farmer: new bid. Outbid buyers: outbid. Buyer: accepted / rejected"]], widths=["22%", "78%"]))
    parts.append(fig(d_bid_states(), "A single bid's life-cycle. Every revision is kept, so the full history feeds price analysis."))
    parts.append(callout("remember", "In the stress test, 400 concurrent bids from 3 buyers produced 118 accepted and 282 correctly rejected by the ladder rule, with zero server errors — and exactly one ACTIVE bid per buyer per term afterwards."))
    parts.append("</section>")

    # ---------------------------------------------------------------- flows 2
    parts.append(chapter("Core flows, part 2: accepting, paying and rewards"))
    parts.append(h2("6.4  Accepting a bid and the transaction"))
    parts.append(p("When the farmer accepts, the service locks the listing, checks the 24-hour acceptance window, marks the bid ACCEPTED and the listing SOLD, creates the <b>transaction</b>, rejects all other active bids (they remain visible as the ‘final comparison’), and creates <b>pending</b> sale points for the farmer."))
    parts.append(fig(d_txn_states(), "Transaction life-cycle. Cancelling after payment and before dispatch refunds the buyer's wallet and voids the pending points."))
    parts.append(table(["State", "Meaning", "Who moves it"], [["PENDING_PAYMENT", "Accepted; buyer has 24 h to pay", "system (expiry sweeper)"], ["PAID", "Wallet debited; receipt number issued", "buyer"], ["DISPATCHED", "Farmer marks produce ready/sent", "farmer"], ["COMPLETED", "Buyer confirms delivery (and ‘as described’)", "buyer"], ["EXPIRED / CANCELLED", "Unpaid 24 h / cancelled; pending points voided", "system / users / admin"], ["REFUNDED", "Cancelled after payment; wallet credited", "buyer, farmer or admin"]], widths=["26%", "50%", "24%"]))
    parts.append(h2("6.5  The prepaid wallet (sandbox — no payment gateway)"))
    parts.append(fig(d_wallet_seq(), "Top-up through the built-in sandbox: it signs a callback exactly like a gateway would, and our server verifies it."))
    parts.append(ul(["The wallet is <b>buyers only</b>; funding is optional until a payment is due.", "A callback is accepted only if its HMAC-SHA256 signature and amount match; a repeated callback changes nothing (idempotent).", "Paying a bid debits with key <code>pay:&lt;txn&gt;</code>; a refund credits with <code>refund:&lt;txn&gt;</code>. Retrying either is harmless.", "A balance below ₹500 triggers a low-balance notification; the balance can never go negative (HTTP 402)."]))
    parts.append(callout("warn", "There is <b>no real payment gateway</b> and no real money moves. This was a deliberate, repeated requirement: everything must be free. The sandbox proves the security design (signed callbacks, idempotency) without a vendor."))
    parts.append(h2("6.6  Reward points"))
    parts.append(table(["Event", "Points", "Notes"], [["Complete profile", "50", "once"], ["List produce", "10", "daily cap 50"], ["Respond to a bid (accept or reject)", "2", "daily cap 10"], ["Buyer confirms ‘as described’", "20", "per sale"], ["Completed sale", "1 per ₹100", "PENDING at acceptance → CONFIRMED at completion → VOID on cancel/refund/expiry"]], widths=["42%", "18%", "40%"]))
    parts.append(p("Points are <b>loyalty credits</b>, not cash or a loan: 1 point = ₹1 off in the store, capped at 20% of an order, never below zero. Redeeming is a negative ledger row; cancelling the order returns the points."))
    parts.append("</section>")

    # ---------------------------------------------------------------- fairdeal
    parts.append(chapter("FairDeal in depth"))
    parts.append(p("FairDeal is pure, unit-tested Python (<code>fairdeal.py</code>). For each active bid it computes:"))
    parts.append(code("gross       = price_per_qtl × quantity_kg / 100\ntransport   = 0                                   if buyer picks up\n            = distance_km × rate × quantity_qtl    if farmer delivers (rate default ₹1.50 / qtl / km)\nhandling    = ₹10 per qtl (editable)\nnet_total   = gross − transport − handling − other\nnet_per_qtl = net_total / quantity_qtl\nunsold_kg   = lot size − bid quantity            (bids may be partial)"))
    parts.append(p("<b>Distance</b> is the straight-line (haversine) distance between the farmer's and the buyer's OpenStreetMap-derived coordinates — clearly labelled an estimate because road distance is longer. The farmer can change the rate, handling and other costs as a <b>what-if</b>; nothing is saved."))
    parts.append(h2("Worked example (computed by the real code)"))
    parts.append(p("A 1,000 kg tomato lot at Shivamogga receives four bids. Ranked by <i>price</i> the Nashik buyer wins; ranked by what the farmer <i>keeps</i>, the order changes."))
    parts.append(table(["Buyer", "Term", "Bid ₹/qtl", "Distance", "Transport ₹", "You keep ₹/qtl", "Price rank", "Net rank"],
                       [[r["buyer"], "Pickup" if r["term"] == "PICKUP" else "Deliver", f"{float(r['price']):,.0f}", f"{float(r['distance_km']):.0f} km" if r["term"] == "DELIVER" else "—", f"{float(r['transport']):,.0f}", f"<b>{float(r['net_per_qtl']):,.0f}</b>", r["price_rank"], r["net_rank"]] for r in fx_rows]))
    labels = [r["buyer"].split()[0] for r in fx_rows]
    parts.append(fig(vbar("Bid price vs what the farmer keeps (₹ per quintal)", labels, [[float(r["price"]) for r in fx_rows], [float(r["net_per_qtl"]) for r in fx_rows]], ["Bid price", "Farmer keeps (net)"], 660, 250,
                          note="Computed with fairdeal.rank(); distances are straight-line estimates."), "The highest bid (Nashik) is not the best deal once transport is subtracted."))
    if insight:
        parts.append(callout("remember", esc(insight["text"])))
    parts.append(callout("why", "Putting the calculation in the backend and letting the agent merely <i>explain</i> it means the same number appears on the bidding screen, in the agent's answer and in the tests. There is one source of truth."))
    parts.append("</section>")

    # ---------------------------------------------------------------- realtime + store
    parts.append(chapter("Core flows, part 3: live updates, store, admin and reports"))
    parts.append(h2("6.8  Real-time updates"))
    parts.append(p("Each listing has a sequence number that increases with every change. Events (bid, reject, accept, void, notification) are queued on the database session and broadcast over WebSockets only after the transaction commits. If a client sees a gap in sequence numbers, or reconnects after a dropped connection, it simply refetches the order book. The connection holds no database session while idle."))
    parts.append(callout("remember", "Two real bugs were found here by the tests: a WebSocket that kept a database transaction open, and endpoints that blocked the server's event loop while waiting for a row lock. Both were fixed (Chapter 7)."))
    parts.append(h2("6.9  Equipment store, company interface and orders"))
    parts.append(ul(["Products (equipment, seeds, fertilizers, tools) belong to a company; companies create <b>offers</b> with a discount and validity period.", "Price for a farmer = list price − farmer discount − best offer − points (≤ 20% cap). Buyers can pay from the wallet; farmers pay on delivery.", "Compare up to 3 products side by side; recommendations match the crops on the farmer's profile.",
                     "Orders move PLACED → PACKED → SHIPPED → DELIVERED (companies advance them); cancelling returns stock, points and wallet money."]))
    parts.append(h2("6.13  Admin and audit"))
    parts.append(p("The admin can verify buyers and companies, suspend users, hide listings, cancel listings, void active bids and cancel/refund transactions — each with a recorded reason. Every such action writes an <b>audit log</b> row (actor, action, target, reason, time). Points rules (profile, listing, respond, accurate, sale ratio, cap) are admin-editable settings."))
    parts.append(h2("6.14  Analytics and reports"))
    parts.append(p("<code>/api/analytics/*</code> returns chart-ready series computed from live rows (never invented): bids per day, lots by status, price-vs-market, points over time, wallet balance over time, spend by crop, platform trade value, users by role, company revenue and redemptions. Charts have text alternatives and hidden data tables for screen readers. <code>/reports</code> adds Print/Save-as-PDF and CSV export."))
    parts.append(h2("6.15  Demo conveniences"))
    parts.append(ul(["<b>Rich demo dataset</b> (<code>demo_data.py</code>): 6 farmers, 7 buyers, 3 companies, 36 lots in every state, ~200 bids over 30 days, transactions in every status, consistent ledgers, orders, chats, notifications, offers, audit trail — so no screen is empty.", "<b>Profile switcher</b> (demo mode only): one click signs you into any seeded account; credentials are listed and copyable. No password is stored in the browser."]))
    parts.append("</section>")

    # ---------------------------------------------------------------- market + forecast
    parts.append(chapter("Market intelligence and the forecast"))
    parts.append(p("The market dashboard shows latest prices per market with 4-week and 1-year change, history versus current, a demand view (market arrivals plus platform activity as a labelled proxy), a ‘where to sell’ ranking (price minus estimated transport) and a forecast."))
    parts.append(h2("How the current forecast works"))
    parts.append(ol(["Take the weekly modal price series for a crop and market.", "Build features: the last 4 prices (as ratios), an 8-week average, and week-of-year sine/cosine (seasonality).", "Train a <b>Ridge regression</b> on the first 75% of weeks; test on the last 25% (<b>time-ordered</b>, never shuffled).",
                     "Compare with a <b>naive baseline</b> (last price carried forward) using MAE and RMSE.", "If the model does not beat the baseline on MAE, <b>show the baseline and say so</b>.", "Roll forward 4 weeks and draw an ~80% band from the validation error (grows with √horizon)."]))
    parts.append(fig(vbar("Model vs naive baseline — mean absolute error (₹/qtl, lower is better)", [m[0] for m in fm], [[m[1] for m in fm], [m[2] for m in fm]], ["Ridge model", "Naive baseline"], 660, 240,
                          note="Demo seed data, Bengaluru market. The model wins for volatile seasonal crops and loses for flat ones — and the screen says so."), "Honest forecasting: results on the demo data."))
    parts.append(callout("warn", "The market data currently in the app is a <b>synthetic, labelled demo seed</b>. PriceNet was evaluated separately on <b>real Agmarknet history (2012–2016, historical)</b>; the result is in the PriceNet section."))
    parts.append(callout("viva", "<i>“Isn't it bad that the model sometimes loses to the baseline?”</i> — No, it is the honest result. A forecast that cannot beat ‘tomorrow = today’ should not be trusted, and our screen shows the baseline in that case instead of pretending."))
    parts.append("</section>")

    # ---------------------------------------------------------------- agent + languages
    parts.append(chapter("KrishiSathi, languages and voice"))
    parts.append(h2("6.11  The agent"))
    parts.append(fig(d_agent(), "The agent never calculates by itself: tools return numbers, templates carry them, translation keeps them."))
    parts.append(ul(["<b>Intent detection</b> uses multilingual keyword lexicons (crops and intents in the major scripts), normalises Indian digits and units (kg, quintal, ton). An optional <i>local</i> Ollama model can translate text the lexicons miss; without it the agent works fine.",
                     "<b>Tools</b>: market prices, market recommendation, forecast, best bid (own listings only, calls the same FairDeal code), listing draft, points, offers, FAQ.", "<b>Answers</b> are English templates plus numbers returned by tools. The UI translates the template with the same locale files as the UI and inserts the numbers unchanged.",
                     "<b>Safety</b>: the agent never publishes, bids, accepts, redeems or pays on its own. A draft returns an HMAC-signed, 15-minute, user-bound action token; only a button on screen (POST /agent/confirm) executes it. Listing and chat text are treated as untrusted data; prompt-injection attempts change nothing. Every turn is logged."]))
    parts.append(callout("why", "LLMs can invent numbers. By letting only backend code produce numbers and using the model (if any) only for understanding text, we remove the main way an AI assistant could mislead a farmer about money."))
    parts.append(h2("6.12  Languages and voice"))
    parts.append(fig(d_i18n(), "How the interface becomes multilingual. A translation is rejected if it damages a placeholder such as {name}."))
    cov_rows = sorted(((k, round(v * 100)) for k, v in cov.items() if k not in ("brx", "doi", "kok")), key=lambda x: -x[1])
    if cov_rows:
        parts.append(fig(hbar("UI translation coverage by language (% of 672 strings)", cov_rows, 660, 60, "%", [BLUE], "{:g}", max_v=100), "Machine-translated (NLLB-200) and unreviewed. Bodo, Dogri and Konkani have no free model and show a labelled Hindi fallback."))
    parts.append(table(["Capability", "How", "Limit to state openly"], [["UI text", "NLLB-200 locally + hand-corrected core vocabulary for Kannada and Hindi", "Unreviewed by native speakers; Santali partly translated"], ["Right-to-left", "Logical CSS (start/end) and per-script Noto fonts; Urdu, Kashmiri, Sindhi mirror correctly", "—"],
                                           ["Voice in", "Browser Web Speech API with the language tag", "Coverage varies by browser; real recorded-audio recognition not automated"], ["Voice out", "Browser voices (English, Hindi here) + local MMS-TTS for Kannada", "Other languages show text with a notice"]], widths=["18%", "47%", "35%"]))
    parts.append("</section>")

    # ---------------------------------------------------------------- testing
    parts.append(chapter("Testing and quality", "C — QUALITY"))
    parts.append(p("The project was built test-first for the rules that matter (ladders, accept/reject, transaction states, wallet, refunds, points, FairDeal, permissions, concurrency, OTP). Browser flows were added as each feature landed."))
    parts.append(fig(d_tests(), "Automated checks. Backend tests run on a real PostgreSQL database, not a mock."))
    parts.append(table(["Layer", "Examples of what is proved"], [
        ["Unit", "FairDeal maths (pickup=0 transport, reversal, what-if), agent lexicons and unit conversion, OTP normalisation"], ["Integration (API + DB)", "Full trade, wallet/refund reconciliation, forged and duplicate callbacks, role and ownership checks, analytics equal the ledgers, demo-data consistency"],
        ["Concurrency", "50 simultaneous bids keep the ladder consistent; double accept creates exactly one sale; 8 simultaneous OTP verifies create one session"], ["End-to-end (real browser)", "Register → list → bid → accept → pay → complete (desktop and 360 px, 6 of 6 consecutive runs); ladder rules; wallet; search/chat; company → store → redeem → track; agent; market; admin; dropped-connection recovery; 23 languages; OTP screen; empty-state crawl of every persona"],
        ["Accessibility", "axe-core WCAG 2 A/AA on 36 page scans (all roles, desktop + 360 px): 0 findings; keyboard-only path"], ["Load", "autocannon + 400-bid storm: 0 server errors, integrity intact"], ["Security / hygiene", "Secret scan over files and history, npm audit, pip-audit: clean"]], widths=["22%", "78%"]))
    if load.get("results"):
        rows = [(k.split(" (")[0], v.get("rps", 0)) for k, v in load["results"].items()]
        parts.append(fig(hbar("Load test — requests per second by endpoint", rows, 660, 200, " rps", [GREEN]), "Single backend instance on a laptop shared with other jobs; shows behaviour under load, not production capacity."))
        parts.append(fig(donut("Bid storm: what happened to 400 concurrent bids", [("Accepted", 118), ("Rejected by ladder rule (409)", 282), ("Server errors", 0)]), "The ladder rejected 282 bids that arrived too low at that moment — exactly the intended behaviour. No errors; one ACTIVE bid per buyer afterwards."))
    parts.append(h2("Bugs the tests caught (and we fixed)"))
    parts.append(table(["#", "Bug", "How it was found", "Fix"], [
        ["1", "WebSocket held a database transaction for its whole life (blocked maintenance, would exhaust the pool)", "End-to-end reset timed out", "Authenticate, then release the connection"], ["2", "Async endpoints with a blocking DB session froze the server while waiting on a row lock (double accept deadlocked on the real server)", "Browser double-accept test (hidden from the in-process test client)", "Plain def endpoints (thread pool) + publish events after commit"],
        ["3", "Agent matched ‘rice’ inside ‘price’; Marathi inflected crop names missed", "Agent test suite", "Word-boundary lexicons, extra stems"], ["4", "Caption grey below WCAG contrast; charts lacked text; tables not keyboard-reachable; label-in-name on header buttons", "axe-core scan", "Darker tokens, chart tables, focusable regions"],
        ["5", "Header too wide on 360 px in translated languages; hidden chart tables widened pages; long unbroken words", "23-language browser test", "Compact header, wrapped hidden tables, overflow-wrap"], ["6", "First load-test bid storm placed no bids (all rejected)", "Reviewing results", "Rewrote storm with integrity checks"],
        ["7", "Sold lots showed an empty bidding board; cancelled/draft lots showed empty panels", "Empty-state crawl", "Final comparison kept; clear notices"], ["8", "OTP: vague errors, no cooldown, old codes still valid, odd phone formats rejected", "OTP review + 31 new tests", "Structured errors, cooldown, supersede, normalisation"]], widths=["4%", "44%", "24%", "28%"]))
    parts.append("</section>")

    # ---------------------------------------------------------------- security
    parts.append(chapter("Security model"))
    parts.append(table(["Threat", "Defence in the project"], [
        ["Stolen/guessed login", "scrypt password hashing; OTP hashed, 5 tries, cooldown, single use; JWT with expiry; suspended users blocked on every request"], ["Acting on someone else's data", "Role checks on every route and <b>object-level</b> checks in handlers (and in agent tools); others' records return 403/404"],
        ["Double spending / double winning", "Single DB transaction, row locks, partial unique indexes, idempotency keys"], ["Forged payment callback", "HMAC-SHA256 over intent|status|amount, verified server-side; amount must match; duplicates ignored"],
        ["Shill / fake bids", "Verified buyers only; no withdrawals; revision history; admin void with reason; blind order book hides rival names (TrustShield adds ML detection next)"], ["Prompt injection / AI misuse", "Agent cannot write without a signed on-screen confirmation; user-bound, expiring token; untrusted text never executed"],
        ["Injection (SQL/XSS)", "Parameterised ORM queries; React escapes output; Pydantic validates input; image upload checks size and magic bytes"], ["Secrets in the repo", "Secret scan over history; .env ignored; production refuses default dev secrets"], ["Abuse", "Login throttle, OTP limits, input size limits"],
        ["Dev tools leaking to production", "Reset and profile-switch endpoints return 404 unless ALLOW_DEV_RESET=1"]], widths=["30%", "70%"]))
    parts.append(h2("The independent red-team audit: 16 findings, all fixed"))
    parts.append(p("After the features were built, one fresh reviewer who knew nothing about the build tried to break the running system and read the code. It found 16 real problems. Each was fixed and is pinned by an automated test (26 security tests in <code>test_security.py</code>). Full table: <code>docs/SECURITY_AUDIT.md</code>."))
    parts.append(table(["#", "Severity", "What was wrong", "How it was fixed"], [
        ["1", "Critical", "Published default JWT / payment secrets let anyone forge an admin token or a payment callback", "No built-in secrets: production must set strong ones (fails closed), otherwise a random secret is generated per machine"],
        ["2", "High", "OTP code returned in the API response", "Shown only when the demo flag is explicitly set"],
        ["3", "High", "Demo reset / login-as callable by any web page", "Needs a custom header a browser page cannot send cross-site; demo-looking accounts cannot be self-registered"],
        ["4", "High", "docker-compose exposed PostgreSQL without a password", "Password required, bound to localhost"],
        ["5", "Medium", "Wash trading farmed points; sandbox top-ups unlimited", "Per-sale and per-pair daily points caps; top-up limits"],
        ["6", "Medium", "Dust and absurd-price bids", "Minimum quantity, price capped at 10x expected"],
        ["7", "Medium", "Pool radius bypassed by editing location; inflated quantities", "Location locked while pooled; quantity cap"],
        ["8", "Medium", "Forecast endpoint a CPU denial-of-service", "Concurrency cap, single-flight, per-user rate limit"],
        ["9", "Medium", "18 inputs caused HTTP 500; no body-size limit", "Bounds on every field, 2 MB cap, clean 422 errors"],
        ["10", "Medium", "Agent confirm token replayable", "Single-use token stored in the database; draft re-validated"],
        ["11", "Medium", "WebSocket rooms open to anyone; bids revealed the buyer", "Rooms limited to owner, admin, verified buyers; buyer hidden"],
        ["12", "Medium", "OTP cooldown raceable; phone squatting", "Per-number lock, per-IP limit"],
        ["13", "Medium", "No login lockout; timing revealed accounts; weak passwords", "Throttling, constant-time dummy hash, password policy"],
        ["14", "Low", "Anonymous users saw drafts and exact farm coordinates; trust scores enumerable", "Live lots only, coarse location, trust visible to counterparties only"],
        ["15", "Low", "No security headers / CSP; uploads open to all roles", "CSP and headers on API and web; uploads restricted and sandboxed"],
        ["16", "Info", "Sandbox endpoints ungated; unpinned dependencies", "SANDBOX_PAYMENTS switch; versions recorded in requirements.lock.txt"]], widths=["5%", "11%", "46%", "38%"]))
    parts.append(callout("warn", "<b>Residual risks, stated honestly:</b> the sign-in token lives in browser storage for 7 days with no revocation (an httpOnly cookie would be stronger); the rate limiter is per process; the WebSocket token travels in the query string; collusion between a farmer and a buyer still needs KYC in production."))
    parts.append(callout("remember", "<b>Say this in the viva:</b> 16 findings by an independent reviewer, 16 fixed, each with a regression test. Together with the functional bugs the final count is 32 product bugs found and fixed, 0 open."))
    parts.append("</section>")

    # ---------------------------------------------------------------- honest limits
    parts.append(chapter("What is simulated or limited"))
    parts.append(table(["Item", "Status", "Why / how to say it"], [
        ["OTP delivery", "Simulated", "No SMS provider (free build). Code shown on screen, labelled."], ["Payments", "Sandbox", "No payment gateway. Signed callbacks and idempotency are real."], ["Market prices", "Synthetic demo seed → real data loading", "Real Agmarknet history from CEDA is being imported; until then labelled ‘Demo seed’."],
        ["Distances", "Straight-line estimates", "Road distance is longer; FairDeal labels it."], ["Translations", "Machine-translated, unreviewed", "A native speaker should review before real use."], ["Bodo, Dogri, Konkani", "Hindi fallback, labelled", "No free translation model exists; we do not pretend."],
        ["Voice recognition", "Browser service; real audio not automated", "Needs a human with a microphone to verify per language."], ["Quality grade", "Farmer-declared", "Shown as such; independent grading is future work."], ["Logistics", "Estimated, not booked", "We do not book trucks."]], widths=["22%", "28%", "50%"]))
    parts.append("</section>")

    # ---------------------------------------------------------------- planned
    parts.append(chapter("The new features in detail (built and tested)", "D — NEW FEATURES"))
    parts.append(fig(d_roadmap(), "Status of every feature: built, and what remains on the roadmap."))
    parts.append(h2("PriceNet: our own price-forecast ensemble"))
    parts.append(p("<b>Use case.</b> A farmer with a perishable crop and a bid on the table needs a <i>range</i> of likely prices over the next days, not a single guess. The original forecast was a single Ridge model. We built our own model by <b>stacking several different algorithms</b> and learning how much to trust each — which is usually more accurate and more robust than any one of them."))
    parts.append(fig(d_pricenet(), "PriceNet: four base models → a learned combination → an honest range → the WaitWise advisor."))
    parts.append(table(["Piece", "Role", "Why it helps"], [["Seasonal-naive / ETS", "Strong, simple baseline that captures seasonality", "Hard to beat on flat, stable crops"], ["Ridge (lags + season)", "Linear model on recent prices and week-of-year", "Fast, explainable (already built)"], ["HistGradientBoosting", "Non-linear model on the same features", "Captures regime changes and interactions"],
                                          ["Chronos-Bolt Tiny", "Pretrained time-series foundation model, zero-shot, probabilistic (Apache-2.0, ~35 MB, CPU)", "Brings knowledge from ~100 B observations; no training needed"], ["Meta-learner", "Non-negative weights learned from out-of-fold predictions (rolling origin)", "Learns which model to trust, per crop"], ["Conformal band", "Turns past errors into P10 / P50 / P90", "Honest, calibrated uncertainty"]], widths=["22%", "42%", "36%"]))
    parts.append(p("<b>Evaluation (non-negotiable, done).</b> Rolling-origin validation on real Agmarknet history, in three disjoint folds (weights / calibration / evaluation), against the naive baseline and each single model. <b>If the ensemble does not win, the screen shows the baseline</b> — the same honesty rule as today."))
    parts.append(h2("WaitWise: ‘Accept now or wait?’"))
    parts.append(p("For each bid it compares <b>accept now</b> (FairDeal net) with <b>wait k days</b>: expected future price from PriceNet × (1 − spoilage over k days) − storage cost, adjusted for <b>rain risk</b> (free Open-Meteo forecast: precipitation probability), the live <b>bid momentum</b> (how fast good bids arrive) and a farmer <b>urgency</b> slider. Output: <i>“Accept now: ₹X. Wait 4 days: expected ₹Y (₹a–₹b), 38% chance it beats today's best bid. Suggestion: accept the best bid, or sell 60% now.”</i>"))
    parts.append(callout("why", "Selling is an irreversible decision under uncertainty — a classic optimal-stopping problem. Research on storage decisions shows risk-averse sellers do better selling in pieces. We add what grain studies lack for perishables: spoilage and weather. (Evidence: NABCONS/NABARD post-harvest loss ranges — tomato ~11–12%.)"))
    parts.append(h2("TrustShield: AI integrity guardian"))
    parts.append(p("<b>Use case.</b> Both sides fear fake bids (shill bidding), non-payment and mis-described produce. A shill bidder pushes the price up with bids they never intend to win. We combine <b>four detectors</b> and a trust score."))
    parts.append(fig(d_trustshield(), "TrustShield: four algorithms vote; the admin sees explanations, the farmer sees a simple badge."))
    parts.append(table(["Detector", "Type", "What it finds"], [["Isolation Forest", "Unsupervised", "Bidders whose pattern is easy to ‘isolate’ from the crowd"], ["One-Class SVM", "Unsupervised", "Behaviour outside the boundary of normal bidding"], ["Local Outlier Factor", "Unsupervised, density-based", "Bidders unusual compared with their neighbours"], ["Gradient Boosting", "Supervised (trained on the public UCI Shill Bidding dataset: 6,321 labelled records)", "Learned shill signatures"]], widths=["22%", "30%", "48%"]))
    parts.append(p("Features come from our own bid history and match those proven in research: bidding ratio, early bidding, last-minute inactivity, successive self-outbidding, winning ratio and tendency to bid for one seller. The output is a 0–100 risk score with plain reasons — a <b>flag, never an accusation</b>. Buyers and farmers also earn a <b>Trust Score</b> from payment speed, ‘as described’ confirmations and cancellations."))
    parts.append(h2("KrishiPool: neighbour pooling for truckload bids"))
    parts.append(fig(d_pool(), "Small lots become one truckload lot; a buyer bids once; proceeds are split fairly."))
    parts.append(p("Farmers with the same crop within a few kilometres and overlapping harvest dates are suggested a pool (‘3 farmers within 12 km: 2,200 kg unlocks a truckload bid’). Each member confirms on screen. Buyers bid on the pooled lot; on acceptance the amount is split by <b>quantity × grade factor</b>, transport cost is shared, and FairDeal shows each member's net. Evidence: collective selling lifted prices ~2% and income ~39% for Guntur chilli farmers in one study; critics warn that heterogeneous pools can underperform — so pools use the lowest declared grade or a grade-weighted split."))
    parts.append(h2("Roadmap (not built)"))
    parts.append(table(["Feature", "Idea"], [["DemandBoard", "Buyers post what they want; farmers are matched by crop, harvest date, distance and price; a wallet hold makes the commitment real (forward contracts, no loans)"], ["PassportQR", "Photo-based quality estimate (SigLIP, Apache-2.0) plus a tamper-evident QR passport per lot"], ["Mandi Pulse", "OpenStreetMap map coloured by net price after transport with weather"], ["Production hardening", "Real SMS gateway, escrow settlement, KYC, native-reviewed translations"]], widths=["22%", "78%"]))
    parts.append(h2("Free-only matrix"))
    parts.append(table(["Component", "Cost", "Access"], [["Chronos-Bolt Tiny", "Free (Apache-2.0)", "Hugging Face, no login"], ["Open-Meteo weather", "Free, no key (CC BY 4.0, 10k calls/day non-commercial)", "Public API"], ["UCI Shill Bidding data", "Free (CC BY 4.0)", "Public download"], ["CEDA Agmarknet prices", "Free government open data (cite source)", "Portal download"], ["NLLB-200, MMS-TTS", "Free (research licences)", "Hugging Face, no login"], ["Payments / SMS / paid LLMs", "<b>None used</b>", "—"]], widths=["30%", "45%", "25%"]))
    parts.append(callout("warn", "PriceNet, WaitWise, TrustShield and KrishiPool are built and merged; the roadmap items above are <b>not</b> built. Each built feature has its own tests (13, 7 and 13 backend tests, plus browser tests) and a plain-language explainer in docs/explain/."))
    parts.append("</section>")

    # ---------------------------------------------------------------- run & demo
    parts.append(chapter("Running and demonstrating the project", "E — USING IT"))
    parts.append(h2("Start everything (local, free)"))
    parts.append(code("# database (portable PostgreSQL, port 5433) is already initialised\ncd backend && python seed.py                 # rich demo data (add --minimal for the small test set)\nALLOW_DEV_RESET=1 uvicorn app.main:app --port 8000\ncd frontend && npm run build && npx next start -p 3000\n# optional Kannada voice:  uvicorn service:app --port 8001   (in tts/)\n# reset to a clean demo:   curl -X POST \"localhost:8000/api/dev/reset?mode=demo\""))
    parts.append(h2("Accounts"))
    parts.append(table(["Role", "Login", "Password / OTP"], [["Farmers", "Mobile 9000000001 … 9000000006", "OTP shown on screen (simulated)"], ["Buyers", "buyer1, buyer2, buyer3, buyer5, buyer6 @agriconnect.demo (buyer4 is unverified on purpose)", "Demo@1234"], ["Companies", "agrotech, kisan, newco @agriconnect.demo", "Demo@1234"], ["Admin", "admin@agriconnect.demo", "Demo@1234"]], widths=["16%", "52%", "32%"]))
    parts.append(callout("try", "In demo mode use the amber <b>Switch profile</b> button in the header to jump between accounts with one click."))
    parts.append(h2("The 8-minute demo"))
    parts.append(ol(["Register a new farmer (new number, pick Kannada) — note the ‘Simulated OTP’ banner.", "Complete the profile (+50 points); list tomatoes (typed, or by voice with confirmation).", "Buyer adds sandbox funds — balance, history, receipt.", "Three buyers bid and raise; the farmer's screen updates without a reload.",
                     "Open FairDeal: ‘Price rank #2 → Net rank #1’; try the what-if rate.", "Reject one bid, accept the best; the listing closes, the transaction and <i>pending</i> points appear.", "Buyer pays from the wallet; farmer dispatches; buyer confirms; points become confirmed.", "Extras: store + points, agent, market forecast, language switch (Urdu = right-to-left), admin audit, reports."]))
    parts.append("</section>")

    # ---------------------------------------------------------------- viva
    parts.append(chapter("Viva: questions and honest answers"))
    qa = [("How is this different from eNAM?", "eNAM is a government platform tied to registered APMC markets and licensed traders. We prototype direct farmer-to-buyer listings with a transparent live order book, a net-income view (FairDeal), a multilingual voice agent, and rewards/equipment. We do not claim to replace eNAM or to be unique."),
          ("How do you stop fake bids?", "Only admin-verified buyers can bid; bids cannot be withdrawn; every revision is kept; the admin can void with a recorded reason; rival names are hidden from other buyers. TrustShield adds ML-based detection."),
          ("What if a buyer never pays?", "The transaction expires after 24 hours unpaid; the buyer pays from a prepaid wallet (no credit); the lot can be relisted."), ("Why a prepaid wallet?", "No credit risk: the buyer must hold funds before paying, and refunds are simple ledger entries."),
          ("Is the payment real?", "No. It is a sandbox that signs and verifies callbacks like a gateway; no real money moves, by design, because the project must be free."), ("Is the OTP real?", "The logic is real (hash, expiry, tries, single use); the delivery is simulated and labelled."),
          ("Where does FairDeal's distance come from?", "A straight-line (haversine) estimate between OpenStreetMap-derived coordinates. It is labelled an estimate."), ("Why can't the highest bid be trusted blindly?", "Because transport and handling can erase the price advantage. FairDeal shows what the farmer actually keeps."),
          ("How do you prevent two people winning the same bid?", "A row lock on the listing plus a partial unique index allowing only one ACCEPTED bid per listing; tested with simultaneous accepts."), ("What happens if two payment callbacks arrive?", "The idempotency key makes the second a no-op; the balance is credited once."),
          ("How can the agent be wrong?", "It never calculates; numbers come from backend tools and are inserted verbatim. It cannot write without an on-screen confirmation, and it works without any LLM."), ("What is a ledger and why use one?", "An append-only table where balance = sum of rows. It is auditable and avoids lost updates."),
          ("How do you know the forecast is good?", "Time-ordered validation against a naive baseline with MAE/RMSE. If the model does not win, the baseline is shown."), ("What is stacking?", "Training a meta-model on the out-of-fold predictions of several base models to learn how much to trust each one."),
          ("Why four algorithms in PriceNet/TrustShield?", "Different algorithms make different mistakes; combining them is more robust, and the meta-learner learns per-crop trust."), ("What is conformal prediction?", "A method that turns past forecast errors into a range with a guaranteed coverage rate, without assuming a distribution."),
          ("How is the system tested?", "Rules first (pytest on real PostgreSQL), then browser end-to-end flows, accessibility scans, load and security checks."), ("Does it work on a phone?", "Yes: designed for 360 px, large touch targets, keyboard accessible; tested at 360 px."),
          ("All 22 languages?", "All are selectable. 19 are machine-translated (unreviewed); Bodo, Dogri and Konkani have no free model and show a labelled Hindi fallback; voice coverage depends on the browser."), ("What would you do with more time?", "Real SMS and escrow, KYC, real data feeds, native-reviewed translations, DemandBoard and PassportQR."),
          ("What is the business model?", "Farmers stay free. Possible revenue: a small buyer-side fee, company-sponsored offers, premium analytics for wholesalers. A proposal, not validated revenue."), ("What are the biggest risks?", "Collusion needs KYC in production; quality is farmer-declared; machine translations need review; forecasts are uncertain.")]
    qa += [("Did anyone try to hack it?", "Yes. An independent reviewer with no knowledge of the build attacked the running system and read the code: 16 findings (1 critical, 3 high, 9 medium, 2 low, 1 info). All were fixed and each has a regression test. The report says what is still a residual risk."),
           ("What was the most serious security hole?", "Published default secrets: anyone could forge an admin login or a payment callback. Now there are no built-in secrets: production refuses to start without strong ones and development generates a random one per machine."),
           ("Why are some limits relaxed in the demo?", "Automated tests sign in hundreds of times from one address and would trip the real limits. A switch, set only by the demo start script, relaxes them; production keeps the strict limits.")]
    for i, (q, a) in enumerate(qa, 1):
        parts.append(f'<div class="qa"><div class="q">Q{i}. {esc(q)}</div><div class="a">{a}</div></div>')
    parts.append("</section>")

    # ---------------------------------------------------------------- cheat sheet + appendix
    parts.append(chapter("Cheat sheet and appendix"))
    parts.append(h2("Numbers worth memorising"))
    parts.append(table(["Item", "Value"], [["Minimum bid increment", "₹5 per quintal, per delivery term"], ["Anti-sniping", "bid in last 60 s → reset to 60 s, max 5 times"], ["Acceptance window after end", "24 hours"], ["Payment window", "24 hours"], ["1 quintal", "100 kg"], ["Points", "profile 50 · list 10 · respond 2 · accurate 20 · sale 1/₹100; 1 point = ₹1; ≤ 20% of an order"], ["OTP", "6 digits · 5 min · 5 tries · 20 s cooldown · 5 codes / 10 min"],
                                            ["Low wallet balance", "₹500"], ["Forecast split", "75% train / 25% test, time-ordered; ~80% band"], ["Tables / languages", "16 tables · 22 scheduled languages + English"], ["Tests (latest)", f"{data.TESTS['backend_total']} backend · {data.TESTS['e2e_full_run']} end-to-end (+{data.TESTS['e2e_new_since']} new) · 36 accessibility scans, 0 findings"]], widths=["32%", "68%"]))
    parts.append(h2("State machines at a glance"))
    parts.append(table(["Object", "States"], [["Listing", "DRAFT → LIVE → ENDED → SOLD | UNSOLD; CANCELLED"], ["Bid", "ACTIVE → SUPERSEDED | REJECTED | ACCEPTED | VOIDED"], ["Transaction", "PENDING_PAYMENT → PAID → DISPATCHED → COMPLETED; EXPIRED, CANCELLED, REFUNDED"], ["Order", "PLACED → PACKED → SHIPPED → DELIVERED; CANCELLED"], ["Points entry", "PENDING → CONFIRMED | VOID"]], widths=["25%", "75%"]))
    parts.append(h2("API index (generated from the live OpenAPI schema)"))
    if eps:
        parts.append(table(["Group", "Endpoints"], [[f"<b>{g}</b>", "<br>".join(f"<code>{m} {esc(pth)}</code>" for m, pth in sorted(v, key=lambda x: (x[1], x[0]))[:14]) + (f"<br>… +{len(v) - 14} more" if len(v) > 14 else "")] for g, v in sorted(eps.items())], widths=["16%", "84%"]))
    parts.append(h2("Where to look in the code"))
    parts.append(table(["I want to understand…", "Open"], [["The bidding rules", "backend/app/bidding.py"], ["Transactions, refunds, expiry", "backend/app/transactions.py"], ["Wallet and points ledgers", "backend/app/core.py"], ["FairDeal maths", "backend/app/fairdeal.py (+ tests/test_fairdeal.py)"], ["The agent", "backend/app/agent.py"], ["OTP", "backend/app/routes_core.py (otp_request / otp_verify), tests/test_otp.py"], ["The forecast", "backend/app/forecast.py"], ["The bidding screen", "frontend/src/app/listings/[id]/page.tsx"], ["Languages", "frontend/src/lib/i18n.tsx, scripts/translate_nllb.py"], ["End-to-end tests", "frontend/e2e/*.spec.ts"], ["Demo data", "backend/demo_data.py"]], widths=["38%", "62%"]))
    parts.append("</section>")
    return parts


CSS = """
*{box-sizing:border-box}
body{font-family:'Segoe UI',Calibri,Arial,sans-serif;font-size:10.4pt;line-height:1.55;color:#1b2a22;margin:0}
h1,h2,h3{font-family:Georgia,'Times New Roman',serif;color:#123524;line-height:1.2}
h1{font-size:25pt;margin:6px 0 14px;padding-bottom:8px;border-bottom:3px solid #d9992b}
h2{font-size:14.5pt;margin:20px 0 8px;color:#1d5a3a;break-after:avoid}
h3{font-size:12pt;margin:12px 0 4px}
p{margin:6px 0 9px;text-align:left}
code,pre{font-family:Consolas,'Courier New',monospace}
code{background:#eef5ee;padding:1px 4px;border-radius:3px;font-size:9.2pt}
pre{background:#f6f3ea;border:1px solid #e4ddcb;border-radius:6px;padding:9px 11px;font-size:8.3pt;line-height:1.38;white-space:pre-wrap;break-inside:avoid}
ul,ol{margin:6px 0 10px 18px;padding:0}li{margin:3px 0}
.chapter{break-before:page}
.chno{font-size:8.5pt;letter-spacing:2px;color:#8f5a0b;font-weight:700;min-height:12px}
figure{margin:10px 0 12px;break-inside:avoid;text-align:center}
.fig{width:100%;height:auto;max-width:100%}
figcaption{font-size:8.8pt;color:#55655b;margin-top:4px;text-align:center}
table{width:100%;border-collapse:collapse;margin:8px 0 12px;font-size:9pt;break-inside:auto}
th{background:#1d5a3a;color:#fff;text-align:left;padding:6px 8px;font-weight:600}
td{padding:5px 8px;border-bottom:1px solid #e4ddcb;vertical-align:top}
tr:nth-child(even) td{background:#faf8f1}
tr{break-inside:avoid}
.call{border-left:5px solid;border-radius:4px;padding:7px 11px;margin:9px 0;font-size:9.6pt;break-inside:avoid}
.call b{display:block;font-size:8.6pt;letter-spacing:.8px;text-transform:uppercase;margin-bottom:2px}
.why{background:#eef5ee;border-color:#1d5a3a}.why b{color:#1d5a3a}
.remember{background:#fcf5e3;border-color:#d9992b}.remember b{color:#8f5a0b}
.viva{background:#dce8f3;border-color:#2f5d8a}.viva b{color:#254e78}
.warn{background:#f6ddd7;border-color:#a83a2b}.warn b{color:#8f2d20}
.try{background:#efe9fb;border-color:#5b3fa0}.try b{color:#5b3fa0}
.qa{break-inside:avoid;margin:7px 0;border:1px solid #e4ddcb;border-radius:6px;overflow:hidden}
.q{background:#1d5a3a;color:#fff;padding:5px 10px;font-weight:600;font-size:9.6pt}
.a{padding:6px 10px;font-size:9.6pt;background:#fffefb}
.cover{height:262mm;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(160deg,#123524 0%,#1d5a3a 60%,#2f7a52 100%);color:#fff;padding:26mm 18mm;margin:-18mm -16mm 0;border-radius:0}
.cv-top{letter-spacing:6px;color:#d9992b;font-weight:700;font-size:13pt}
.cv-title{font-size:54pt;color:#fff;border:0;margin:6px 0;line-height:1.05}
.cv-sub{font-size:16pt;color:#dcebdc;margin:0 0 28px}
.cv-box{background:rgba(255,255,255,.1);border-left:5px solid #d9992b;padding:10px 16px;border-radius:6px;margin-bottom:26px}
.cv-box p,.cv-meta p{color:#eaf3ea;margin:4px 0}.cv-meta p{font-size:10pt}.cv-note{color:#d9992b!important}
.toc{break-before:page}.toc h1{border-bottom:3px solid #d9992b}
.toc .l1{font-weight:700;margin-top:9px;font-size:11pt}.toc .l2{margin-left:18px;font-size:9.6pt;color:#3f4f46}
.toc a{color:inherit;text-decoration:none;display:flex;justify-content:space-between}.toc .dots{flex:1;border-bottom:1px dotted #b9b3a2;margin:0 6px 4px}
"""


def render(pages=None):
    CH[0] = FIG[0] = TAB[0] = 0
    TOC.clear()
    parts = build()
    toc_html = '<section class="toc"><h1>Contents</h1>' + "".join(
        f'<div class="l{lv}"><a href="#{i}"><span>{esc(t)}</span><span class="dots"></span><span>{(pages or {}).get(i, "")}</span></a></div>' for lv, i, t in TOC if lv == 1 or lv == 2) + "</section>"
    body = "".join(parts).replace("@@TOC@@", toc_html)
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>AgriConnect AI — Study Guide</title><style>{CSS}</style></head><body>{body}</body></html>', list(TOC)


if __name__ == "__main__":
    doc, toc = render()
    OUT.write_text(doc, encoding="utf-8")
    import json
    (OUT.parent / "study_toc.json").write_text(json.dumps(toc), encoding="utf-8")
    print("wrote", OUT, len(doc), "chars;", FIG[0], "figures;", TAB[0], "tables")
