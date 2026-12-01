"""Builds the 14-slide AgriConnect AI deck (.pptx) from the project's own diagrams and evidence.
Usage: .venv/Scripts/python scripts/study/build_deck.py <out.pptx>      (then it renders diagram PNGs with Chrome via Node)
Team names are PLACEHOLDERS in square brackets."""
import json
import subprocess
import sys
from pathlib import Path

sys.argv = [sys.argv[0], sys.argv[1] if len(sys.argv) > 1 else "docs/AgriConnect_Deck.pptx"]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_study_guide as g  # noqa: E402
from diagrams import *  # noqa: E402,F401
import data  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Emu, Inches, Pt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
FIGDIR = ROOT / "docs" / "deck"
FIGDIR.mkdir(parents=True, exist_ok=True)
FC = data.load("final_counts.json", {}) or {}
C = lambda h: RGBColor.from_string(h.lstrip("#").upper())  # noqa: E731
FOREST, DEEP, AMBER, LEAF, CREAM, SKY, TERRA, INK = C("#1D5A3A"), C("#123524"), C("#D9992B"), C("#EEF5EE"), C("#FAF8F1"), C("#2F5D8A"), C("#A83A2B"), C("#1B2A22")
WHITE = C("#FFFFFF")
HEAD, BODY = "Georgia", "Calibri"

# ------------------------------------------------------------------ figures (SVG -> PNG through Chrome)
def figures():
    fx_rows, _ = data.fairdeal_example()
    tsh = data.load("trustshield_uci.json", {}) or {}
    cov = data.coverage()
    T = {**data.TESTS, **FC.get("tests", {})}
    names = {"iforest": "Isolation Forest", "ocsvm": "One-Class SVM", "lof": "Local Outlier Factor", "gbm": "Gradient Boosting", "ensemble": "Combined"}
    d5 = tsh.get("detectors_mean_5_splits", {})
    f1 = hbar("F1 on held-out auctions (UCI)", [(names[k], d5[k]["f1"]) for k in names], 660, 150, "", [GREEN, AMBER, BLUE, RED, "#5b3fa0"], "{:.2f}", max_v=1) if d5 else ""
    covs = sorted(((k, round(v * 100)) for k, v in cov.items() if k not in ("brx", "doi", "kok")), key=lambda x: -x[1])
    steps = {"a": (6, 40, 120, 60, "List crop", GREEN_XL, GREEN), "b": (146, 40, 120, 60, "Live bidding", AMBER_L, AMBER), "c": (286, 40, 120, 60, "Accept best", GREEN_XL, GREEN), "d": (426, 40, 120, 60, "Pay from wallet", AMBER_L, AMBER), "e": (566, 40, 108, 60, "Delivered", GREEN_XL, GREEN)}
    flow = states(steps, [("a", "b", "", False), ("b", "c", "", False), ("c", "d", "", False), ("d", "e", "", False)], 680, 140, 13)
    tests = hbar("Automated checks", [("Backend (pytest)", T.get("backend_total", 0)), ("End-to-end browser", T.get("e2e_total", T.get("e2e_full_run", 0))), ("Accessibility scans (0 findings)", 36)], 660, 150, "", [GREEN, BLUE, AMBER], "{:g}")
    return {"eco": g.d_ecosystem(), "flow": flow,
            "fair": vbar("Bid price vs what the farmer keeps (₹ / quintal)", [r["buyer"].split()[0] for r in fx_rows], [[float(r["price"]) for r in fx_rows], [float(r["net_per_qtl"]) for r in fx_rows]], ["Bid price", "Farmer keeps"], 660, 260),
            "card": g.d_waitwise_card(), "pricenet": g.d_pricenet(), "trust": g.d_trustshield(), "f1": f1, "pool": g.d_pool(), "agent": g.d_agent(), "cov": hbar("Translation coverage (%)", covs, 660, 60, "%", [BLUE], "{:g}", max_v=100),
            "layers": g.d_layers(), "tests": tests, "road": g.d_roadmap()}


def render_figures():
    figs = figures()
    html = "<!doctype html><meta charset=utf-8><style>body{margin:0;background:#fff;font-family:'Segoe UI',Calibri,Arial}.f{display:inline-block;width:1000px;padding:8px;background:#fff}svg{width:100%;height:auto}</style>" + "".join(f'<div class="f" id="{k}">{v}</div>' for k, v in figs.items() if v)
    (FIGDIR / "figs.html").write_text(html, encoding="utf-8")
    js = ("import path from 'node:path';import {pathToFileURL} from 'node:url';import {createRequire} from 'node:module';"
          "const {chromium}=createRequire(path.resolve('package.json'))('@playwright/test');const b=await chromium.launch({channel:'chrome'});"
          "const p=await b.newPage({viewport:{width:1100,height:900},deviceScaleFactor:2});await p.goto(pathToFileURL(path.resolve('../docs/deck/figs.html')).href);"
          "for(const el of await p.locator('.f').all()){const id=await el.getAttribute('id');await el.screenshot({path:'../docs/deck/'+id+'.png'});}await b.close();")
    (FIGDIR / "shoot.mjs").write_text(js, encoding="utf-8")
    subprocess.run(["node", str(FIGDIR / "shoot.mjs")], cwd=ROOT / "frontend", check=True)


# ------------------------------------------------------------------ slide helpers (16:9, 13.333 x 7.5 in)
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
N = [0]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def tx(slide, x, y, w, h, text, size=22, bold=False, color=INK, font=BODY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, line in enumerate(text.split("\n")):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        r = para.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, font
    return tb


def card(slide, x, y, w, h, fill=LEAF, line=C("#CFC8B4")):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.color.rgb = line
    s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def pic(slide, name, x, y, w=None, h=None):
    p = FIGDIR / f"{name}.png"
    if not p.exists():
        return None
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(p), Inches(x), Inches(y), **kw)



SHOTS = ROOT / "docs" / "screenshots"


def shot(slide, name, x, y, w, caption=None):
    """A real screenshot of the running app, with a thin border and a caption underneath."""
    f = SHOTS / f"{name}.png"
    if not f.exists():
        raise SystemExit(f"missing screenshot {f}")
    pc = slide.shapes.add_picture(str(f), Inches(x), Inches(y), width=Inches(w))
    pc.line.color.rgb = C("#CFC8B4"); pc.line.width = Pt(1.25)
    if caption:
        tx(slide, x, y + pc.height / 914400 + 0.05, w, 0.4, caption, 14, True, FOREST)
    return pc


def new(title, notes, dark=False):
    s = prs.slides.add_slide(BLANK)
    N[0] += 1
    bg(s, DEEP if dark else CREAM)
    if not dark:
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.22), prs.slide_height)
        bar.fill.solid(); bar.fill.fore_color.rgb = FOREST; bar.line.fill.background()
        tx(s, 0.7, 0.35, 11.9, 1.0, title, 36, True, DEEP, HEAD)
        tx(s, 0.7, 7.05, 8, 0.35, "AgriConnect AI · github.com/chaya-coder/Agriconnect", 12, False, C("#55655B"))
        tx(s, 11.6, 7.05, 1.2, 0.35, str(N[0]), 12, False, C("#55655B"), align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def badge(slide, x, y, w, text, fill=AMBER, color=DEEP):
    b = card(slide, x, y, w, 0.42, fill, fill)
    tx(slide, x, y + 0.02, w, 0.38, text, 14, True, color, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def icon_card(slide, x, y, w, h, glyph, title, sub, fill=LEAF):
    card(slide, x, y, w, h, fill)
    tx(slide, x + 0.2, y + 0.15, 1.0, 0.8, glyph, 36, True, FOREST)
    tx(slide, x + 1.1, y + 0.2, w - 1.3, 0.6, title, 22, True, DEEP, HEAD)
    tx(slide, x + 0.2, y + 1.05, w - 0.4, h - 1.1, sub, 18, False, INK)


def build():
    T = {**data.TESTS, **FC.get("tests", {})}
    bugs = FC.get("bugs", {})
    # 1 title
    s = new("", "Welcome. AgriConnect AI helps farmers trade directly and fairly: live bidding, honest numbers and their own language. We will show what it does, how it works and how we proved it.", dark=True)
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(2.0), Inches(1.6), Inches(0.08)); line.fill.solid(); line.fill.fore_color.rgb = AMBER; line.line.fill.background()
    tx(s, 0.9, 2.2, 11.5, 1.2, "AgriConnect AI", 66, True, WHITE, HEAD)
    tx(s, 0.9, 3.5, 11.5, 1.0, "Farmers trade directly, fairly — live bidding, honest numbers, in your language.", 28, False, C("#DCEBDC"))
    tx(s, 0.9, 5.4, 11.5, 0.9, "[TEAM NAMES + USNs]  ·  Guide: [GUIDE NAME]\nDept. of CS&E, JNN College of Engineering, Shivamogga  ·  [YEAR]", 18, False, C("#EAF3EA"))
    # 2 problem
    s = new("Farmers sell far below what buyers pay", "The gap between farm-gate and consumer price is a well-known problem. Intermediaries take a cut, prices are hard to see, and most apps speak only English. Our problem statement asks for a direct, transparent platform in all 22 languages.")
    for i, (gl, t, sub) in enumerate([("₹", "Middlemen take a cut", "Direct trade removes unnecessary layers."), ("◔", "Prices are hard to see", "Live demand and prices, in one place."), ("文", "Apps speak English", "22 scheduled languages, voice first.")]):
        icon_card(s, 0.7 + i * 4.1, 2.0, 3.8, 3.2, gl, t, sub)
    tx(s, 0.7, 5.7, 11.5, 0.6, "Source: problem statement, CS&E JNNCE — no invented statistics.", 16, False, C("#55655B"))
    # 3 ecosystem
    s = new("One platform, four roles", "Farmers list and accept; buyers bid and pay from a prepaid wallet; companies sell inputs and sponsor offers; the admin verifies and audits. It is free for farmers, with no payment gateway and no paid API.")
    pic(s, "eco", 1.5, 1.6, w=10.2)
    badge(s, 0.7, 6.45, 6.2, "Free for farmers · no gateway · no paid API", LEAF, FOREST)
    # 4 flow
    s = new("How a trade works", "Five steps. Every step is a single safe database transaction, so two people can never win the same lot and money is never lost. The wallet is a labelled sandbox.")
    pic(s, "flow", 0.9, 2.0, w=11.5)
    card(s, 0.9, 4.7, 11.5, 1.2, LEAF)
    tx(s, 1.1, 4.85, 11.1, 0.9, "Every step is one database transaction — row locks, unique indexes, append-only ledgers.", 22, True, FOREST, HEAD, anchor=MSO_ANCHOR.MIDDLE)
    badge(s, 0.9, 6.2, 3.2, "Wallet = sandbox")
    # 5 FairDeal
    s = new("The highest bid is not always the best deal", "FairDeal subtracts transport and handling from every bid and ranks by what the farmer keeps per quintal. In this real computed example Nashik bids the most but Bengaluru, picking up, leaves the farmer more.")
    pic(s, "fair", 0.7, 1.5, w=8.3)
    card(s, 9.3, 1.7, 3.5, 3.4, LEAF)
    tx(s, 9.5, 1.85, 3.1, 3.1, "net = price × quantity\n− transport − handling\n\nRanks by what you keep.\nFlags price reversals.", 20, False, INK)
    badge(s, 9.3, 5.4, 2.0, "Estimate")
    # 6 WaitWise + PriceNet
    s = new("WaitWise + PriceNet: accept now or wait?", "PriceNet is our own model: five predictors with learned weights and an honest range. WaitWise turns it into a decision with spoilage and rain risk. On real government price history PriceNet beat the stays-the-same baseline on six of eight series.")
    pic(s, "card", 0.5, 1.5, w=7.0)
    pic(s, "pricenet", 7.6, 1.6, w=5.3)
    card(s, 0.7, 4.3, 6.6, 1.5, LEAF)
    tx(s, 0.9, 4.4, 6.2, 1.3, "On real government prices (rice and wheat, 2012–2016): beat the baseline on 6 of 8 series.", 20, True, FOREST, anchor=MSO_ANCHOR.MIDDLE)
    badge(s, 0.7, 6.1, 3.6, "Forecast · estimate, not guaranteed")
    # 7 TrustShield
    s = new("TrustShield: can we trust this bid?", "Four detectors vote on shill-bidding patterns. Validated on 6,321 labelled auction records the combination reaches ROC-AUC 0.99. A flag is a signal for the admin to review, never an accusation.")
    pic(s, "trust", 0.5, 1.5, w=7.6)
    pic(s, "f1", 8.2, 1.7, w=4.8)
    tx(s, 0.8, 5.0, 11.5, 1.2, "Validated on 6,321 labelled records (UCI). A flag is a signal, not an accusation.", 20, False, INK)
    # 8 KrishiPool
    s = new("KrishiPool: small farmers, truckload power", "Nearby farmers with the same crop pool their lots into one truckload lot. A buyer bids once; the money is split by quantity and grade, and nobody sells below their own minimum.")
    pic(s, "pool", 0.7, 1.7, w=11.9)
    badge(s, 0.7, 5.6, 6.2, "Nobody sells below their own minimum price", LEAF, FOREST)
    # 9 agent
    s = new("KrishiSathi: a voice agent that cannot invent numbers", "The agent understands speech or text, calls backend tools, and puts the numbers it receives unchanged into a translated answer. Nothing is published, bid or paid without a confirmation tap. All 22 languages are selectable; translations are machine-made and labelled unreviewed.")
    pic(s, "agent", 0.5, 1.5, w=7.6)
    pic(s, "cov", 8.2, 1.6, w=4.8)
    badge(s, 0.7, 5.6, 4.5, "22 languages + English"); badge(s, 5.4, 5.6, 4.2, "Machine-translated · unreviewed", LEAF, FOREST)
    # 9b real screenshots (the running app)
    s = new("See it working: the farmer's side", "Real screenshots of the running app, with the demo data. The farmer's dashboard shows insight charts; the live bidding room ranks every bid by what the farmer keeps after transport.")
    shot(s, "03-farmer-dashboard", 0.7, 1.45, 5.9, "Farmer dashboard: insights, points, live lots")
    shot(s, "05-live-bidding-fairdeal", 6.9, 1.45, 5.9, "Live bidding room with FairDeal ranking")
    badge(s, 0.7, 6.3, 6.0, "Real screenshots · demo data", LEAF, FOREST)
    s = new("See it working: WaitWise + PriceNet", "On a live lot the farmer sees whether to accept now or wait, with spoilage and rain risk. PriceNet shows its forecast range, and says plainly when it does not beat the naive baseline.")
    shot(s, "20-waitwise", 0.7, 1.45, 5.9, "WaitWise: accept now or wait (labelled Estimate)")
    shot(s, "21-pricenet", 6.9, 1.45, 5.9, "PriceNet: forecast range vs baseline")
    badge(s, 0.7, 6.3, 6.0, "Forecast · estimate, not guaranteed", LEAF, FOREST)
    s = new("See it working: TrustShield + KrishiPool", "The admin sees a risk queue with plain reasons, and a flag is a signal, not an accusation. KrishiPool lets farmers pool into one truckload lot, with each member's share shown.")
    shot(s, "22-trustshield-admin", 0.7, 1.45, 5.9, "TrustShield: explained risk queue for the admin")
    shot(s, "24-krishipool", 6.9, 1.45, 5.9, "KrishiPool: one truckload lot, shares per farmer")
    badge(s, 0.7, 6.3, 6.0, "Flags are signals, never accusations", LEAF, FOREST)
    s = new("See it working: buyer and admin", "The buyer's bid form and the admin overview with the audit trail.")
    shot(s, "13-buyer-bid-form", 0.7, 1.45, 5.9, "Buyer bid form")
    shot(s, "14-admin-overview", 6.9, 1.45, 5.9, "Admin overview and audit")
    badge(s, 0.7, 6.3, 6.0, "Sandbox wallet · simulated OTP", LEAF, FOREST)
    s = new("See it working: any language, any phone", "The interface in Kannada and in right-to-left Urdu, and the bidding room on a 360 pixel phone. Translations are machine-made and labelled unreviewed.")
    shot(s, "16-kannada-dashboard", 0.7, 1.45, 4.0, "Kannada")
    shot(s, "17-urdu-rtl-dashboard", 4.9, 1.45, 4.0, "Urdu (right-to-left)")
    shot(s, "19-mobile-360-bidding", 9.5, 1.3, 2.3, "360 px phone")
    badge(s, 0.7, 6.3, 6.0, "22 languages · machine-translated, unreviewed", LEAF, FOREST)
    # 10 architecture
    s = new("Architecture in five layers", "A modular monolith: one backend, one database, one web client, plus free local AI services for translation, Kannada voice and forecasting. Simple to run and easy to test.")
    pic(s, "layers", 2.4, 1.4, h=5.4)
    # 11 integrity
    s = new("Integrity and security by design", "These are the quiet heroes: the database itself prevents double wins and negative balances, callbacks are signed, OTPs are hashed with limits, every route checks roles and ownership, and the AI never acts without a confirmation tap. In a stress test of 400 simultaneous bids there were zero server errors.")
    items = [("🔒", "Row locks", "No double wins"), ("🧾", "Append-only ledgers", "Money you can audit"), ("✍", "Signed callbacks", "HMAC-SHA256"), ("#", "OTP hashed", "5 tries · cooldown"), ("👤", "Role + owner checks", "Every route"), ("✔", "Confirm before acting", "AI never writes alone")]
    for i, (gl, t, sub) in enumerate(items):
        icon_card(s, 0.7 + (i % 3) * 4.1, 1.6 + (i // 3) * 2.45, 3.8, 2.2, gl, t, sub)
    badge(s, 0.7, 6.45, 6.8, "400 simultaneous bids → 0 server errors", AMBER)
    # 12 quality
    s = new("Tested like a product", "Rules were written as tests first. Backend tests use a real PostgreSQL; browser tests drive the real app on desktop and phone; accessibility, load and security passes complete the picture. The final bug count comes from the audit.")
    pic(s, "tests", 0.7, 1.6, w=7.4)
    for i, t in enumerate(["Stress & concurrency", "Security red-team", "Accessibility WCAG 2 AA", "360 px phones"]):
        card(s, 8.6, 1.6 + i * 0.95, 4.2, 0.8, LEAF); tx(s, 8.8, 1.65 + i * 0.95, 3.9, 0.7, "✔  " + t, 20, True, FOREST, anchor=MSO_ANCHOR.MIDDLE)
    found = bugs.get("found")
    badge(s, 0.7, 5.6, 6.0, f"Bugs found and fixed: {found} / {bugs.get('fixed', found)}" if found else "Bugs found and fixed: [FINAL COUNT]")
    # 13 limits + roadmap
    s = new("Honest limits and what comes next", "We say plainly what is simulated today: OTP delivery, payments, the live market feed and the translations. The roadmap is real SMS and escrow, KYC, native-reviewed translations and three more features.")
    card(s, 0.7, 1.6, 5.8, 4.6, LEAF); tx(s, 0.95, 1.75, 5.3, 0.6, "Simulated today", 24, True, TERRA, HEAD)
    tx(s, 0.95, 2.5, 5.3, 3.6, "•  SMS OTP (code shown, labelled)\n•  Payments (sandbox, no real money)\n•  Live market feed (demo seed)\n•  Translations (machine, unreviewed)", 20)
    card(s, 6.9, 1.6, 5.8, 4.6, LEAF); tx(s, 7.15, 1.75, 5.3, 0.6, "Next", 24, True, FOREST, HEAD)
    tx(s, 7.15, 2.5, 5.3, 3.6, "•  Real SMS + escrow, KYC\n•  Native-reviewed translations\n•  DemandBoard\n•  PassportQR\n•  Mandi Pulse map", 20)
    # 14 thanks
    s = new("Demo and thank you", "Our four-step demo: a farmer lists, buyers bid, FairDeal and WaitWise advise, the farmer accepts and the buyer pays. Thank you — questions are welcome.")
    for i, t in enumerate(["1  Farmer lists a crop", "2  Buyers bid live", "3  FairDeal + WaitWise advise", "4  Accept, pay, deliver"]):
        card(s, 0.7, 1.6 + i * 1.05, 6.6, 0.9, LEAF); tx(s, 0.95, 1.65 + i * 1.05, 6.2, 0.8, t, 22, True, FOREST, anchor=MSO_ANCHOR.MIDDLE)
    card(s, 8.0, 1.6, 4.7, 4.0, WHITE)
    qr = FIGDIR / "qr.png"
    if qr.exists():
        s.shapes.add_picture(str(qr), Inches(8.6), Inches(1.85), width=Inches(3.5))
    tx(s, 8.1, 5.0, 4.5, 0.5, "github.com/chaya-coder/Agriconnect", 14, True, FOREST, align=PP_ALIGN.CENTER)
    tx(s, 0.7, 6.0, 7.0, 0.9, "Thank you · Questions?   [TEAM NAMES]", 28, True, DEEP, HEAD)


def make_qr():
    try:
        import qrcode
        qrcode.make("https://github.com/chaya-coder/Agriconnect").save(str(FIGDIR / "qr.png"))
    except Exception as e:  # optional: the slide still works without it
        print("QR skipped:", e)


if __name__ == "__main__":
    render_figures()
    make_qr()
    build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print("saved", OUT, "slides:", len(prs.slides))
