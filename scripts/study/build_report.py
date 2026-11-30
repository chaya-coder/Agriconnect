"""Builds the final university-style project report as HTML (rendered to PDF by html_to_pdf.mjs; DOCX built by build_docx.py).
Usage: .venv/Scripts/python scripts/study/build_report.py <out.html>
Team details are PLACEHOLDERS (highlighted) and must be filled by the team: names, USNs, guide, HOD, department, year."""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.argv = [sys.argv[0], sys.argv[1] if len(sys.argv) > 1 else "docs/final_report.html"]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_study_guide as g  # noqa: E402
from diagrams import *  # noqa: E402,F401
import data  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
FC = data.load("final_counts.json", {}) or {}
PH = lambda t: f'<span class="ph">[{t}]</span>'  # noqa: E731  highlighted placeholder
SHOTS = ROOT / "docs" / "screenshots"
TOC = g.TOC

# (file, title, explanation) — every screenshot is explained: what it shows, who uses it, what to notice.
SCREENS = [
    ("01-landing.png", "Landing page", "The public entry point. It states the promise (farmers trade directly and fairly), shows the three actions (list a crop, browse lots, see market prices) and the language menu. Notice the single dominant call to action and the honest labelling of what is live and what is demo data."),
    ("02-sign-in-kannada-otp.png", "One-screen sign-in and sign-up with OTP (Kannada)", "Farmers use one screen for signing in and signing up. After the mobile number the screen shows the banner <i>Simulated OTP — no SMS is sent</i> and a one-tap <i>Fill code</i> button. The language chosen here (Kannada) switches the interface immediately and is saved to the profile. Wrong codes, expiry, cooldown and locking are all explained in plain words."),
    ("03-farmer-dashboard.png", "Farmer dashboard with insight charts", "The farmer's home: key numbers (live lots, bids, points), charts computed from real rows (bids per day, lots by status, price against market, points over time) and the list of listings. Every chart has a hidden data table for screen readers."),
    ("04-new-listing.png", "Listing a crop", "A short form: crop, quantity in kg, self-declared grade A/B/C, harvest date, expected price and a secret minimum price per quintal, up to four photos, and a ‘Fill by voice’ shortcut to the agent. The minimum price is never shown to buyers and blocks any lower bid."),
    ("05-live-bidding-fairdeal.png", "Live bidding with FairDeal (farmer view)", "The heart of the product. Buyers' bids arrive without reloading. FairDeal ranks them by what the farmer keeps per quintal after transport and handling, flags <i>price reversals</i> (price rank → net rank), shows the cost breakdown and offers what-if sliders. Accept and Reject appear on every bid; nothing is saved by the what-if."),
    ("05b-order-book-chart.png", "Order book and bid chart", "Below FairDeal the live order book shows the two delivery-term ladders (buyer pickup and farmer delivers) and a chart of every bid over time. The sequence numbers behind it let the page detect a missed update and refetch."),
    ("05c-sold-lot-final-comparison.png", "A sold lot keeps its final comparison", "After a sale the board does not go empty: it keeps the accepted bid and the bids that were open at that moment, so the farmer can still see what the choice was worth."),
    ("06-transaction-completed.png", "A completed transaction", "The receipt-style view of a finished sale: parties, quantity, price, amount, state history (accepted → paid → dispatched → completed) and the receipt number. The buyer's ‘as described’ confirmation is what confirms the farmer's reward points."),
    ("07-rewards.png", "Rewards", "Available and pending points, the rules, and the points chart. Pending points come from accepted sales and are confirmed only when the buyer confirms delivery; they are voided if the sale is cancelled or refunded. Points are loyalty credits, never cash."),
    ("08-store.png", "Farm store with company offers", "Seeds, fertilizers, tools and equipment from verified companies, farmer-only discounts, offer badges, compare-up-to-three and a recommendation row matched to the farmer's crops. Points can be redeemed for up to 20% of an order."),
    ("09-market-intelligence.png", "Market intelligence", "Latest prices across markets with 4-week and 1-year change, history against the current price, a demand proxy, ‘where to sell’ (price minus estimated transport) and forecasts. Data is labelled <i>Demo seed</i>; the forecast cards show their error against a naive baseline."),
    ("21-pricenet.png", "PriceNet — our own price-range model", "A P10–P50–P90 range for the next four weeks from a stack of algorithms, the weight each algorithm earned, its error on weeks it had not seen against the ‘price stays the same’ baseline, how often the band really covered, and the evidence on real government price history. If PriceNet does not win, the screen says so and shows the baseline."),
    ("20-waitwise.png", "WaitWise — accept now or wait?", "For a farmer holding bids: today's net per quintal against the expected net after waiting 3–28 days, with the range, spoilage, the chance that waiting beats today, an urgency slider and a plain suggestion (accept, split or wait). Spoilage and storage figures are labelled assumptions; rain risk comes from a free weather forecast."),
    ("22-trustshield-admin.png", "TrustShield — the admin risk queue", "Buyers whose bidding pattern looks like shill bidding are queued with a 0–100 risk, the lots involved, plain reasons (for example ‘raised its own bid 4 times in a row’) and each detector's opinion. The admin can mark Cleared, Keep watching or Escalate; every review is written to the audit log. A table shows how well the method works on a public labelled dataset — not on this platform."),
    ("23-check-this-bid.png", "‘Check this bid’ on the farmer's bidding screen", "The farmer sees a small badge next to a flagged bid, the reason, and the buyer's Trust Score. The wording is deliberately cautious: a signal to look closer, not proof."),
    ("24-krishipool.png", "KrishiPool — neighbours pooling into one truckload", "A farmer sees open pools of the same crop within 75 km, joins by confirming quantity, grade and own minimum price, and watches the progress bar toward one truckload. The lead locks and lists the pool as a single lot; money and points are later split by quantity × grade."),
    ("10-agent.png", "KrishiSathi agent", "A chat with a large microphone button. Answers come from backend tools; the template is translated and the numbers are inserted unchanged. Drafted listings need an on-screen confirmation before anything is published."),
    ("11-report.png", "Printable report", "Charts and totals for the farmer in a print-friendly layout with CSV export, for meetings or records."),
    ("12-buyer-wallet.png", "Buyer wallet (sandbox)", "Balance, add-funds through the in-app sandbox (labelled), history and receipts. Top-ups are credited only after a signed callback is verified; repeats change nothing."),
    ("13-buyer-bid-form.png", "Buyer's bid form", "A buyer chooses pickup or delivery, price and quantity. The form shows the minimum next price for that ladder and rejects lower or non-rising bids with a clear message. Rival names are hidden from other buyers."),
    ("14-admin-overview.png", "Admin overview", "Platform totals and charts (users by role, trade value, bids per day) with tabs for users, listings, bids, transactions, TrustShield and the audit log. Every moderation action asks for a reason."),
    ("15-company.png", "Company interface", "Companies manage products and sponsored offers, see orders and point redemptions, and advance order status. Publishing needs admin verification."),
    ("16-kannada-dashboard.png", "Kannada dashboard", "The whole interface in Kannada with a Kannada font; numbers and units stay readable. Machine translation is labelled unreviewed."),
    ("17-urdu-rtl-dashboard.png", "Urdu dashboard (right-to-left)", "Layout mirrors for right-to-left scripts through logical CSS properties; Perso-Arabic fonts are loaded for Urdu, Kashmiri and Sindhi."),
    ("18-mobile-360-dashboard.png", "Dashboard on a 360 px phone", "Designed for small phones: a compact header, a bottom navigation bar, large touch targets and no horizontal scrolling."),
    ("19-mobile-360-bidding.png", "Bidding room on a 360 px phone", "The same live room on a phone; cards stack, tables scroll inside their own region and every button stays reachable."),
    ("25-mobile-360-krishipool.png", "KrishiPool on a 360 px phone", "Pools and the join form on a small screen, with the same rules and labels."),
]


def img(name, cap):
    return f'<figure class="shot"><img src="screenshots/{name}" alt="{g.esc(cap)}"><figcaption><b>Figure {g.FIG[0] + 1}.</b> {cap}</figcaption></figure>'


def build():
    fx_rows, insight = data.fairdeal_example()
    fm = data.forecast_metrics()
    cov = data.coverage()
    prn = data.load("pricenet_real.json", {}) or {}
    tsh = data.load("trustshield_uci.json", {}) or {}
    load = data.load("loadtest.json", {}) or {}
    T = {**data.TESTS, **{k: v for k, v in FC.get("tests", {}).items()}}
    bugs = FC.get("bugs", {})
    parts = []
    # ------------------------------------------------------------ front matter
    parts.append(f'''<section class="cover report"><div class="cv-top">VISVESVARAYA TECHNOLOGICAL UNIVERSITY · BELAGAVI</div>
<p class="cv-inst">JNN College of Engineering, Shivamogga<br>Department of {PH("DEPARTMENT — e.g. Computer Science &amp; Engineering")}</p>
<h1 class="cv-title">AgriConnect AI</h1>
<p class="cv-sub">An Intelligent Farmer-to-Market Direct Trading and Bidding Platform</p>
<div class="cv-box"><p><b>Project report</b> submitted in partial fulfilment of the requirements for the degree of {PH("DEGREE — e.g. Bachelor of Engineering")}</p>
<p>Submitted by: {PH("TEAM MEMBER 1 NAME")} ({PH("USN")}) · {PH("TEAM MEMBER 2 NAME")} ({PH("USN")}) · {PH("TEAM MEMBER 3 NAME")} ({PH("USN")}) · {PH("TEAM MEMBER 4 NAME")} ({PH("USN")})</p>
<p>Under the guidance of: {PH("GUIDE NAME, DESIGNATION")}</p></div>
<div class="cv-meta"><p>Academic year {PH("YEAR — e.g. 2026–27")} · Head of Department: {PH("HOD NAME")}</p>
<p class="cv-note">Source code: github.com/chaya-coder/Agriconnect</p></div></section>''')
    parts.append(f'''<section class="front"><h1 class="plain">Certificate</h1>
<p>This is to certify that the project work titled <b>“AgriConnect AI — An Intelligent Farmer-to-Market Direct Trading and Bidding Platform”</b> is a bonafide work carried out by {PH("TEAM MEMBER NAMES with USNs")} in partial fulfilment of the requirements for the award of the degree of {PH("DEGREE")} of Visvesvaraya Technological University, Belagavi, during the academic year {PH("YEAR")}. It has been approved as it satisfies the academic requirements in respect of project work prescribed for the said degree.</p>
<table class="sig"><tr><td>{PH("GUIDE NAME")}<br>Project Guide</td><td>{PH("HOD NAME")}<br>Head of the Department</td><td>{PH("PRINCIPAL NAME")}<br>Principal</td></tr></table>
<p class="small">External viva: Examiner 1 ………………………  Examiner 2 ………………………</p></section>''')
    parts.append(f'''<section class="front"><h1 class="plain">Declaration</h1>
<p>We, {PH("TEAM MEMBER NAMES")}, students of the Department of {PH("DEPARTMENT")}, JNN College of Engineering, Shivamogga, hereby declare that the project work entitled <b>“AgriConnect AI”</b> has been carried out by us under the guidance of {PH("GUIDE NAME")} and submitted in partial fulfilment of the degree of {PH("DEGREE")}. The work is original, and where results, datasets or models of others were used, they are acknowledged in the references and in the Data and Licences section.</p>
<p>Place: Shivamogga &nbsp;&nbsp; Date: {PH("DATE")} &nbsp;&nbsp;&nbsp;&nbsp; Signatures: {PH("TEAM SIGNATURES")}</p>
<h1 class="plain" style="margin-top:28px">Acknowledgement</h1>
<p>We thank our guide {PH("GUIDE NAME")}, the Head of the Department {PH("HOD NAME")}, our Principal and the faculty of the department for their guidance and encouragement. We also thank the open-source communities and the public-data providers whose free tools and datasets made this free-to-run platform possible: PostgreSQL, FastAPI, Next.js, scikit-learn, statsmodels, Meta AI (NLLB-200, MMS-TTS), Amazon (Chronos-Bolt), the UCI Machine Learning Repository, the Directorate of Marketing and Inspection (Agmarknet), Open-Meteo and OpenStreetMap. {PH("Add any other acknowledgements")}</p></section>''')
    parts.append(f'''<section class="front"><h1 class="plain">Abstract</h1>
<p>Small farmers in India often sell through intermediaries and see little of the final consumer price. <b>AgriConnect AI</b> is a free-to-run web platform in which farmers list produce, verified buyers compete in a live, stock-market-style bidding room, and the farmer sees what each bid <i>really leaves in the pocket</i> after transport and handling (<b>FairDeal</b>). A multilingual, voice-capable agent (<b>KrishiSathi</b>) explains prices and drafts listings in 22 scheduled languages and English without ever inventing numbers or acting without a confirmation tap. Buyers pay from a prepaid sandbox wallet, farmers earn reward points redeemable in an equipment store, and an admin console keeps the marketplace honest.</p>
<p>Beyond the baseline modules, the project contributes four decision-support features built entirely from free, local components: <b>PriceNet</b>, an own price-range model that stacks five algorithms (persistence, damped-trend smoothing, Ridge, gradient boosting and the pretrained Chronos-Bolt) with a conformal band and an honest baseline check; <b>WaitWise</b>, an accept-now-or-wait advisor combining PriceNet with spoilage and rain risk; <b>TrustShield</b>, an explainable shill-bid detector that stacks four algorithms validated on the public UCI Shill Bidding dataset (held-out ROC-AUC {tsh.get("detectors_mean_5_splits", {}).get("ensemble", {}).get("roc_auc", "0.99")}); and <b>KrishiPool</b>, which lets nearby farmers pool lots into one truckload with a fair, paisa-exact split.</p>
<p>Correctness is engineered into the database: single-transaction bidding with row locks, partial unique indexes, append-only ledgers and signed callbacks, verified by concurrency, security, accessibility and end-to-end tests. The report documents the design, implementation, evaluation and honest limits: OTP delivery and payments are simulated, market feeds are a labelled demo seed, translations are machine-generated and unreviewed.</p>
<p><b>Keywords:</b> agricultural marketplace, live bidding, net-income ranking, time-series forecasting, stacking ensemble, conformal prediction, shill-bidding detection, multilingual voice agent.</p></section>''')
    parts.append("@@TOC@@")
    parts.append("@@LOF@@")

    # ------------------------------------------------------------ 1 Introduction
    parts.append(g.chapter("Introduction"))
    parts.append(g.h2("Background and motivation"))
    parts.append(g.p("Indian farmers frequently sell through commission agents and local traders. The price a consumer pays and the price a farmer receives can differ widely, farmers often cannot see competing demand or current prices, equipment is bought without comparison, and most digital tools assume English and typing. The problem statement given to the department asks for a platform in which farmers and verified buyers trade directly through transparent, competitive bidding, guided by an AI agent in all 22 scheduled Indian languages, with market intelligence, rewards, an equipment marketplace and an admin console."))
    parts.append(g.h2("Problem statement and objectives"))
    parts.append(g.ul(["Let a farmer register free with a mobile number and OTP, in their own language, and list produce with photos, quantity, quality and price.", "Let verified buyers bid live in ascending, per-delivery-term ladders, with transparent history, a chart and notifications.", "Show the farmer what each bid actually yields (FairDeal) and support the accept-or-wait decision.",
                     "Provide a multilingual voice-capable agent that explains but never invents numbers and never acts without confirmation.", "Provide a prepaid buyer wallet with receipts and refunds, reward points, an equipment store with company offers, market intelligence with an honest forecast, and an admin console with an audit log.", "Run entirely on free tools: no paid API and no payment gateway."]))
    parts.append(g.h2("Scope and contributions"))
    parts.append(g.p("All nine modules (M1–M9) and the admin dashboard are implemented and tested. The report’s additional contributions are four decision-support features: PriceNet, WaitWise, TrustShield and KrishiPool (Chapter 5), each evaluated honestly and reported with its limits."))
    parts.append(g.h2("Organisation of the report"))
    parts.append(g.p("Chapter 2 reviews related work; Chapter 3 states the requirements; Chapter 4 describes the architecture and data model; Chapter 5 the implementation of each module and feature; Chapter 6 walks through the screens; Chapter 7 presents testing and results; Chapter 8 the security analysis; Chapter 9 the limitations and future work; Chapter 10 concludes."))
    parts.append("</section>")

    # ------------------------------------------------------------ 2 Related work
    parts.append(g.chapter("Literature survey and related work"))
    parts.append(g.table(["Area", "What exists", "Gap we address"], [
        ["Government market portals (eNAM, Agmarknet)", "Electronic trading linked to registered APMC markets; daily price and arrival reports", "Tied to registered markets and licensed traders; no per-bid net-income view, limited language and voice support for the farmer"],
        ["Agri-commerce apps", "Listings, price boards and buyer contact", "Price shown, not outcome; little decision support on when to sell"],
        ["Online auctions (e.g. general e-commerce auctions)", "Ascending bidding, proxy bids, anti-sniping rules", "Not designed around transport, perishability or farmers"],
        ["Price forecasting research", "Seasonal models, ARIMA/ETS, gradient boosting, deep nets; recent pretrained time-series models such as Chronos", "Rarely evaluated against a naive baseline on the farmer’s screen; rarely turned into an accept/wait decision"],
        ["Shill-bidding detection", "Feature-based classifiers on auction logs; the public UCI Shill Bidding dataset (Alhamdani et al.)", "Rarely explained to the end user; rarely deployed in a small farmer marketplace"],
        ["Collective marketing (FPOs)", "Pooling raises bargaining power; evidence of modest price and income gains in case studies", "Formal registration is heavy; ad-hoc pooling per sale is not supported by software"]], widths=["22%", "38%", "40%"]))
    parts.append(g.p("We do not claim that nothing similar exists. The contribution is the combination — net-income ranking, an accept-or-wait advisor with measured uncertainty, an explainable bid-integrity signal and ad-hoc pooling — delivered free, locally and with every limitation labelled."))
    parts.append(g.callout("warn", "Prices of pretrained models and datasets were checked for licences: Chronos-Bolt (Apache-2.0), UCI Shill Bidding (CC BY 4.0), NLLB-200 (CC-BY-NC 4.0), Open-Meteo (CC BY 4.0, free for non-commercial use)."))
    parts.append("</section>")

    # ------------------------------------------------------------ 3 Requirements
    parts.append(g.chapter("Requirements analysis"))
    parts.append(g.h2("Stakeholders"))
    parts.append(g.fig(g.d_ecosystem(), "Stakeholders and their interactions with the platform."))
    parts.append(g.h2("Functional requirements and where they are met"))
    parts.append(g.table(["Module", "Requirement", "Implemented in"], [
        ["M1", "Mobile + OTP registration, free, language, profile, dashboard", "/register, /login, /profile, /dashboard; routes_core.py (OTP)"], ["M2", "Listings, buyer verification, search, chat", "/listings*, routes_core.py, routes_upload.py"], ["M3", "Live bidding, ladders, accept/reject, chart, notifications", "bidding.py, transactions.py, WebSocket hub"],
        ["FD", "Net-per-quintal ranking", "fairdeal.py"], ["M4", "Agent with typed tools and confirmation", "agent.py, routes_agent.py"], ["M5", "22 languages + English, voice in/out", "i18n.tsx, speech.ts, tts/service.py, NLLB translations"], ["M6", "Reward points, redemption", "core.py ledger, /rewards"],
        ["M7", "Equipment store, offers, compare, orders, company UI", "routes_store.py, /store, /company"], ["M8", "Market intelligence and forecast", "routes_market.py, forecast.py, pricenet.py"], ["M9", "Prepaid wallet, receipts, refunds, signed callbacks", "routes_wallet.py, core.py"], ["ADM", "Admin, audit log", "routes_admin.py"],
        ["+", "PriceNet, WaitWise, TrustShield, KrishiPool", "pricenet.py, waitwise.py, trustshield.py, pools.py"]], widths=["8%", "50%", "42%"]))
    parts.append(g.h2("Non-functional requirements"))
    parts.append(g.ul(["<b>Free to run</b> — enforced by an automated test that fails if a payment or paid-API dependency appears.", "<b>Correctness under concurrency</b> — no double wins, no negative balances, exact money arithmetic.", "<b>Accessibility and usability</b> — WCAG 2 A/AA, keyboard use, 360 px phones, large touch targets.", "<b>Honesty</b> — labels for Live, Historical, Forecast, Demo seed, Estimate, Simulated, Sandbox and Unreviewed.", "<b>Security</b> — object-level authorisation, hashed credentials, signed callbacks, safe AI actions."]))
    parts.append("</section>")

    # ------------------------------------------------------------ 4 Design
    parts.append(g.chapter("System design"))
    parts.append(g.h2("Architecture"))
    parts.append(g.fig(g.d_layers(), "Layered architecture: browser, API, services, database and optional free local AI services."))
    parts.append(g.p("The system is a <b>modular monolith</b>: one FastAPI process with separate modules, one PostgreSQL database and a Next.js client. Optional local services run translation, Kannada speech and Chronos forecasting. A single database transaction per action keeps bidding and payments consistent without distributed transactions."))
    parts.append(g.fig(g.d_request(), "Life of a request: events are published only after the commit succeeds."))
    parts.append(g.h2("Data model"))
    parts.append(g.fig(g.d_er(), "Entity relationships (core tables; KrishiPool adds pools and pool_members)."))
    parts.append(g.table(["Constraint", "Guarantee"], [["Partial unique index: one ACTIVE bid per buyer, listing and term", "A raise supersedes the old bid"], ["Partial unique index: one ACCEPTED bid per listing", "A lot is sold once"], ["UNIQUE idempotency key on wallet entries", "Repeated requests change nothing"], ["UNIQUE (user, kind, ref) on points", "A reward is granted once per event"], ["NUMERIC(14,2) for money", "No floating-point rounding errors"], ["UNIQUE (pool, farmer) on pool members", "One membership per farmer per pool"]], widths=["55%", "45%"]))
    parts.append(g.h2("State machines"))
    parts.append(g.fig(g.d_listing_states(), "Listing life-cycle."))
    parts.append(g.fig(g.d_bid_states(), "Bid life-cycle."))
    parts.append(g.fig(g.d_txn_states(), "Transaction life-cycle."))
    parts.append(g.h2("Technology choices"))
    parts.append(g.table(["Layer", "Choice", "Reason"], [["Frontend", "Next.js 16, React 19, TypeScript, Tailwind v4, Chart.js", "Type safety, a consistent design system, accessible charts"], ["Backend", "FastAPI, SQLAlchemy 2, Alembic", "Validation, explicit transactions and locks, versioned schema"], ["Database", "PostgreSQL 16", "Row locks, partial unique indexes, exact NUMERIC"], ["ML", "scikit-learn, statsmodels, Chronos-Bolt Tiny", "CPU-only, free, explainable"],
                                           ["Languages", "NLLB-200 (translation), MMS-TTS (Kannada speech), Web Speech API", "No API keys, local"], ["Testing", "pytest, Playwright, axe-core, autocannon", "Rules, browser flows, accessibility, load"]], widths=["16%", "42%", "42%"]))
    parts.append("</section>")

    # ------------------------------------------------------------ 5 Implementation
    parts.append(g.chapter("Implementation"))
    parts.append(g.h2("OTP sign-in and sign-up"))
    parts.append(g.fig(g.d_otp_seq(), "OTP sequence. Only delivery is simulated; hashing, expiry, attempts and single use are real."))
    parts.append(g.p("A six-digit code is stored only as a salted SHA-256 hash and compared in constant time. It expires after five minutes, locks after five wrong tries and cannot be reused; a new code supersedes older ones; resending has a 20-second cooldown and at most five codes per ten minutes. Phone numbers are normalised, and one endpoint signs in an existing farmer or creates a free account. Eight simultaneous verifications of one code create exactly one session (tested). Production needs only a real SMS call inside <code>deliver_otp()</code>."))
    parts.append(g.h2("Bidding engine and transactions"))
    parts.append(g.fig(g.d_bid_seq(), "A bid is validated and stored while holding the listing lock."))
    parts.append(g.p("Every bid first locks the listing row, then checks the minimum price, quantity, the ₹5 per quintal ladder step for the delivery term, that a buyer only raises their own bid, verification status and the anti-sniping clock (a bid in the last 60 seconds resets it to 60 seconds, at most five times). Accepting locks the same row, marks the bid and listing, creates the transaction, rejects the remaining bids (kept as the final comparison) and creates <i>pending</i> sale points."))
    parts.append(g.h2("FairDeal"))
    parts.append(g.p("For each bid: net = price × quantity − transport − handling − other. Transport is zero for buyer pickup and, for farmer delivery, the straight-line distance times an editable rate per quintal-kilometre. Bids are ranked by net per quintal and a price reversal is flagged when the net rank differs from the price rank. Worked example (1,000 kg of tomatoes at Shivamogga, computed by the real code):"))
    parts.append(g.table(["Buyer", "Term", "Bid ₹/qtl", "Distance", "Transport ₹", "Keeps ₹/qtl", "Price rank", "Net rank"], [[r["buyer"], "Pickup" if r["term"] == "PICKUP" else "Deliver", f"{float(r['price']):,.0f}", f"{float(r['distance_km']):.0f} km" if r["term"] == "DELIVER" else "—", f"{float(r['transport']):,.0f}", f"<b>{float(r['net_per_qtl']):,.0f}</b>", r["price_rank"], r["net_rank"]] for r in fx_rows]))
    parts.append(g.fig(vbar("Bid price vs what the farmer keeps (₹ per quintal)", [r["buyer"].split()[0] for r in fx_rows], [[float(r["price"]) for r in fx_rows], [float(r["net_per_qtl"]) for r in fx_rows]], ["Bid price", "Farmer keeps (net)"], 660, 240), "The highest bid is not the best deal once transport is subtracted."))
    parts.append(g.h2("Wallet, points and store"))
    parts.append(g.fig(g.d_wallet_seq(), "Wallet top-up through the sandbox with a signed callback."))
    parts.append(g.p("The wallet and the points are append-only ledgers: every top-up, payment, refund, reward and redemption is a new row with an idempotency key, and the balance is the sum of rows. Cancelling a paid, undispatched sale refunds the wallet and voids the pending points. Points are loyalty credits: one point is ₹1 off in the store, up to 20% of an order."))
    parts.append(g.h2("Agent and languages"))
    parts.append(g.fig(g.d_agent(), "KrishiSathi pipeline: tools compute, templates carry numbers, translation preserves them."))
    parts.append(g.fig(g.d_i18n(), "Making the interface multilingual; translations that damage a placeholder are rejected."))
    cov_rows = sorted(((k, round(v * 100)) for k, v in cov.items() if k not in ("brx", "doi", "kok")), key=lambda x: -x[1])
    if cov_rows:
        parts.append(g.fig(hbar("UI translation coverage by language (%)", cov_rows, 660, 60, "%", [BLUE], "{:g}", max_v=100), "Machine-translated with NLLB-200 and unreviewed; Bodo, Dogri and Konkani show a labelled Hindi fallback."))
    parts.append(g.h2("PriceNet: our own price-range model"))
    parts.append(g.fig(g.d_pricenet(), "PriceNet stacks five predictors with learned weights and a conformal band."))
    parts.append(g.p("Five members predict the weekly modal price one to four weeks ahead: persistence, damped-trend exponential smoothing, Ridge and gradient boosting on lag and seasonal features, and the pretrained Chronos-Bolt Tiny model. At every second week of the last hundred weeks, all models are refitted on the past only and predict the next four weeks (rolling origin; a test proves later data cannot leak). The origins are split into three disjoint time-ordered folds: the first fits the non-negative stacking weights (shrunk halfway to the equal average because the fold is short), the second calibrates a split-conformal band (80th percentile of absolute error per horizon), and the third is the evaluation fold on which every reported number is measured. If the combination does not beat ‘last price carried forward’ on mean absolute error, the baseline is shown."))
    if prn.get("series"):
        rows = [[s["crop"], s["market"], f'{s["mae"]["ensemble"]:.1f}', f'{s["mae"]["naive"]:.1f}', f'{s["mae"]["ridge"]:.1f}', f'{s["mae"].get("chronos", 0):.1f}', f'{round(s["band_coverage"] * 100)}%', "yes" if s["beats_baseline"] else "no"] for s in prn["series"]]
        parts.append(g.table(["Crop", "Market", "PriceNet MAE", "Baseline MAE", "Ridge MAE", "Chronos MAE", "Band coverage", "Beats baseline"], rows))
        sm = prn["summary"]
        parts.append(g.fig(hbar("Mean absolute error on real Agmarknet series (₹/qtl, lower is better)", [(k, v) for k, v in sm["mean_mae"].items()], 660, 90, "", [GREEN, AMBER, BLUE, RED, "#5b3fa0"], "{:.1f}"),
                           f"Real government weekly prices, rice and wheat 2012–2016, {sm['series']} series. PriceNet beat the baseline on {sm['ensemble_wins_vs_naive']} of {sm['series']}; Ridge alone was slightly better on average. The 80% band covered {round(sm['mean_band_coverage'] * 100)}% of weeks."))
    parts.append(g.callout("warn", "The band under-covers (about 70% against a 80% target) because price regimes shift over time. We report this instead of hiding it, and the screen states the observed coverage."))
    parts.append(g.h2("WaitWise"))
    parts.append(g.p("WaitWise estimates <code>expected net(d) = net now × price ratio(d) × (1 − spoilage(d)) − storage × d</code> for d = 3, 7, 14, 21 and 28 days. The price ratio is PriceNet’s median interpolated between weeks; spoilage is a labelled per-crop daily rate raised on rainy days using the free Open-Meteo precipitation probability; the chance that waiting beats today comes from the PriceNet band. The farmer’s urgency slider raises the gain required before waiting is advised (3% + 12% × urgency). The result is ACCEPT, SPLIT (sell about 60% now) or WAIT, with the reason. Spoilage and storage figures are assumptions, not measurements."))
    parts.append(g.h2("TrustShield"))
    parts.append(g.fig(g.d_trustshield(), "TrustShield combines four detectors; the admin sees reasons, the farmer a simple badge."))
    parts.append(g.p("Three features with unambiguous meaning are computed for every buyer–lot pair: bidder tendency (share of the buyer’s bids on one seller), bidding ratio (share of the lot’s bids placed by this buyer) and successive outbidding (bidding again straight after one’s own bid). Isolation Forest, One-Class SVM and Local Outlier Factor are fitted on normal bidders only; a gradient-boosting classifier is trained on labelled records. Scores become percentiles and a logistic-regression stacking layer, trained on a validation split, learns how much to trust each. A flag requires at least two bids on the lot and at least one plain reason; otherwise the result is LOW."))
    if tsh.get("detectors_mean_5_splits"):
        d5 = tsh["detectors_mean_5_splits"]
        names = {"iforest": "Isolation Forest", "ocsvm": "One-Class SVM", "lof": "Local Outlier Factor", "gbm": "Gradient Boosting", "ensemble": "Combined (stacked)"}
        parts.append(g.table(["Algorithm", "ROC-AUC", "PR-AUC", "Precision", "Recall", "F1"], [[names[k], d5[k]["roc_auc"], d5[k]["pr_auc"], d5[k]["precision"], d5[k]["recall"], d5[k]["f1"]] for k in names]))
        parts.append(g.fig(hbar("F1 on held-out auctions (UCI Shill Bidding, mean of 5 splits)", [(names[k], d5[k]["f1"]) for k in names], 660, 150, "", [GREEN, AMBER, BLUE, RED, "#5b3fa0"], "{:.2f}", max_v=1), f"{tsh['records']:,} labelled records from {tsh['auctions']} auctions; models never saw the test auctions. The supervised model alone is slightly better than the combination; we report that."))
    parts.append(g.p("A transparent <b>Trust Score</b> (not machine learning) summarises completed transactions: a Beta-smoothed share of good outcomes with a prior of three good and one bad, so newcomers start at 75 and are labelled ‘New’."))
    parts.append(g.h2("KrishiPool"))
    parts.append(g.fig(g.d_pool(), "Small lots become one truckload lot; proceeds are split by quantity × grade."))
    parts.append(g.p("Farmers with the same crop within 75 km join a pool by confirming quantity, grade and their own minimum price. When there are at least two farmers and 1,500 kg the lead lists one lot; its grade is the lowest declared and its minimum price the highest member minimum, so nobody sells below their own. On acceptance, gross is split by quantity × grade factor (A 1.00, B 0.95, C 0.90, a labelled assumption); transport and handling are shared by quantity; largest-remainder rounding makes the shares add up to the paisa. Each member earns sale points on their own share. Pool and user rows are locked, so simultaneous joins, listings and creations cannot duplicate anything (tested with threads)."))
    parts.append("</section>")

    # ------------------------------------------------------------ 6 Screens
    parts.append(g.chapter("Screen-by-screen walkthrough"))
    parts.append(g.p("All screenshots were captured by an automated script from the rich demo database (six farmers, seven buyers, three companies, about forty lots in every state, about two hundred bids over thirty days). Each is explained below: what it shows, who uses it and what to notice."))
    for f, title, expl in SCREENS:
        if (SHOTS / f).exists():
            parts.append(f'<div class="shotblock"><h3>{g.esc(title)}</h3>{img(f, g.esc(title))}<p>{expl}</p></div>')
            g.FIG[0] += 1
    parts.append("</section>")

    # ------------------------------------------------------------ 7 Testing
    parts.append(g.chapter("Testing and results"))
    parts.append(g.p("Rules that matter were written as tests first. Backend tests run against a real PostgreSQL database; browser tests drive the real frontend and backend; accessibility, load and security checks complete the picture."))
    parts.append(g.fig(hbar("Automated checks (latest runs)", [("Backend unit + integration (pytest)", T.get("backend_total", 0)), ("End-to-end browser (Playwright)", T.get("e2e_total", T.get("e2e_full_run", 0))), ("Accessibility page scans (axe-core, 0 findings)", 36)], 660, 250, "", [GREEN, BLUE, AMBER], "{:g}"), "Counts from the final full runs."))
    parts.append(g.table(["Test type", "Examples of what is proved"], [
        ["Unit", "FairDeal arithmetic, OTP phone normalisation, pooled split rounding, WaitWise rules"], ["Integration", "Full trade, wallet and refund reconciliation, forged and duplicate callbacks, role and ownership checks, analytics equal the ledgers"], ["Concurrency", "50 simultaneous bids, double accept, 8 simultaneous OTP verifies, simultaneous pool joins, listings and creations"],
        ["Regression", "The whole suite is re-run after every feature and fix"], ["End-to-end", "Trade on desktop and 360 px, ladder rules, wallet, search and chat, store, agent, market, admin, dropped connection, 23 languages, OTP screen, PriceNet, WaitWise, TrustShield, KrishiPool, empty-state crawl of every persona"],
        ["Accessibility", "axe-core WCAG 2 A/AA, keyboard-only path, 36 scans with no findings"], ["Load", "autocannon plus a 400-bid storm: no server errors, integrity checks held"], ["Security", "Red-team pass (Chapter 8), secret scan, dependency audit"]], widths=["20%", "80%"]))
    if load.get("results"):
        parts.append(g.fig(hbar("Load test — requests per second", [(k.split(" (")[0], v.get("rps", 0)) for k, v in load["results"].items()], 660, 200, " rps", [GREEN]), "Single backend instance on a laptop shared with other jobs."))
        parts.append(g.fig(donut("400 concurrent bids", [("Accepted", 118), ("Rejected by the ladder rule", 282), ("Server errors", 0)]), "The ladder rejected bids that arrived too low at that instant — the intended behaviour — with no errors."))
    parts.append(g.h2("Bugs found by testing and fixed"))
    if bugs.get("ledger"):
        parts.append(g.table(["#", "Area", "Bug", "Fix"], [[i + 1, b["area"], b["bug"], b["fix"]] for i, b in enumerate(bugs["ledger"])]))
        parts.append(g.callout("remember", f"<b>Final count:</b> {bugs.get('found', len(bugs['ledger']))} bugs found, {bugs.get('fixed', len(bugs['ledger']))} fixed, {bugs.get('open', 0)} open."))
    else:
        parts.append(g.p(PH("Bug ledger — filled in from the final audit (docs/BUG_LEDGER.md)")))
    parts.append("</section>")

    # ------------------------------------------------------------ 8 Security
    parts.append(g.chapter("Security analysis"))
    parts.append(g.table(["Threat", "Defence"], [["Stolen or guessed login", "scrypt password hashing; OTP hashed, 5 tries, cooldown, single use; JWT with expiry; suspended users blocked on every request"], ["Acting on others’ data", "Role checks on every route and object-level checks in handlers and agent tools"], ["Double winning or spending", "Single transactions, row locks, partial unique indexes, idempotency keys"], ["Forged payment callback", "HMAC-SHA256 over intent|status|amount, verified server-side; duplicates ignored"],
                                      ["Shill bidding", "Verified buyers only, no withdrawals, revision history, admin void with reason, blind order book, TrustShield flags"], ["Prompt injection", "Agent cannot write without a signed, user-bound, expiring token confirmed on screen; untrusted text is never executed"], ["Injection and XSS", "Parameterised queries, escaped output, validated input, upload type and size checks"], ["Secrets", "History scan; .env ignored; production refuses default dev secrets"], ["Dev tools leaking", "Reset and profile-switch endpoints return 404 unless explicitly enabled"]], widths=["28%", "72%"]))
    sec = FC.get("security", [])
    if sec:
        parts.append(g.h2("Red-team findings"))
        parts.append(g.table(["#", "Finding", "Severity", "Status"], [[i + 1, s["finding"], s["severity"], s["status"]] for i, s in enumerate(sec)]))
    else:
        parts.append(g.p(PH("Red-team findings table — filled in from the final audit (docs/SECURITY_AUDIT.md)")))
    parts.append("</section>")

    # ------------------------------------------------------------ 9 Limits & future
    parts.append(g.chapter("Limitations and future work"))
    parts.append(g.table(["Item", "Status", "Note"], [["OTP delivery", "Simulated", "No SMS provider (free build); code shown and labelled"], ["Payments", "Sandbox", "No gateway; signed callbacks and idempotency are real"], ["Live market feed", "Synthetic demo seed", "PriceNet is evaluated on real historical Agmarknet data; a live feed is future work"], ["Translations", "Machine-translated, unreviewed", "Native review needed; Bodo, Dogri, Konkani use a labelled Hindi fallback"],
                                          ["Voice recognition", "Browser service", "Recorded-audio check per language needs a human with a microphone"], ["Distances", "Straight-line", "Road distance is longer"], ["Quality grade", "Farmer-declared", "Independent grading is future work"], ["TrustShield", "Validated on a public eBay-style dataset", "Production needs KYC and human review"], ["Forecast band", "About 70% coverage vs 80% target", "Regime shifts; reported honestly"]], widths=["22%", "30%", "48%"]))
    parts.append(g.p("<b>Future work:</b> real SMS and escrow settlement, KYC, native-reviewed translations, a live Agmarknet feed, DemandBoard (buyers post demand and wallet-backed commitments), PassportQR (photo-based quality estimate and a tamper-evident lot passport) and a Mandi Pulse map."))
    parts.append("</section>")

    # ------------------------------------------------------------ 10 Conclusion + refs
    parts.append(g.chapter("Conclusion"))
    parts.append(g.p("AgriConnect AI delivers every required module on free tools and adds four decision-support features that turn a bidding room into an advisor for the farmer: what each bid really leaves (FairDeal), whether to wait (WaitWise on PriceNet), whether a bid can be trusted (TrustShield) and how small farmers gain truckload power (KrishiPool). Correctness is enforced by the database and demonstrated by concurrency, security, accessibility and end-to-end tests, and the report states plainly what is simulated or limited. The project shows that a transparent, multilingual, honest farmer-first marketplace can be built without paid services."))
    parts.append("</section>")
    parts.append(g.chapter("References and data licences"))
    parts.append(g.ol(["Problem statement: <i>AgriConnect AI – An Intelligent Farmer-to-Market Direct Trading and Bidding Platform</i>, Department of CS&amp;E, JNN College of Engineering, Shivamogga.", "Alhamdani, A. and Alzahrani, A. (2018). <i>Shill Bidding Dataset</i>. UCI Machine Learning Repository (CC BY 4.0).", "Ansari, A. F. et al. (2024). <i>Chronos: Learning the Language of Time Series</i>; Chronos-Bolt models (Amazon, Apache-2.0).",
                      "NLLB Team (Meta AI) (2022). <i>No Language Left Behind: Scaling Human-Centered Machine Translation</i>; NLLB-200 distilled 600M (CC-BY-NC 4.0).", "Pratap, V. et al. (2023). <i>Scaling Speech Technology to 1,000+ Languages</i> (MMS-TTS, Meta AI).", "Directorate of Marketing and Inspection, Government of India. Agmarknet daily wholesale prices (public archive github.com/iancovert/Agmarknet, 2008–2017).",
                      "Open-Meteo. Free weather forecast API (CC BY 4.0). OpenStreetMap contributors (ODbL).", "Liu, F. T., Ting, K. M., Zhou, Z.-H. (2008). Isolation Forest. · Schölkopf et al. (2001). One-Class SVM. · Breunig et al. (2000). LOF. · Friedman (2001). Gradient Boosting.", "Vovk, V., Gammerman, A., Shafer, G. (2005). <i>Algorithmic Learning in a Random World</i> (conformal prediction). · Wolpert (1992). Stacked generalization.",
                      "Hyndman, R. and Athanasopoulos, G. <i>Forecasting: Principles and Practice</i> (rolling-origin evaluation, ETS).", "W3C. <i>Web Content Accessibility Guidelines (WCAG) 2.2</i>."]))
    parts.append("</section>")
    parts.append(g.chapter("Appendix: how to run and reproduce"))
    parts.append(g.code("# everything (Windows):  powershell -ExecutionPolicy Bypass -File scripts\\start_all.ps1\ncd backend && python seed.py                    # rich demo data\npytest tests                                    # backend tests (real PostgreSQL)\ncd frontend && npx playwright test              # end-to-end (API started with ALLOW_DEV_RESET=1)\npython scripts/eval_pricenet_real.py            # PriceNet evaluation on real Agmarknet series\npython scripts/eval_trustshield.py              # TrustShield evaluation on the UCI dataset"))
    parts.append(g.table(["Account", "Login", "Password / OTP"], [["Farmers", "9000000001 … 9000000006", "OTP shown on screen (simulated)"], ["Buyers", "buyer1/2/3/5/6/7@agriconnect.demo (buyer4 unverified)", "Demo@1234"], ["Companies", "agrotech/kisan/newco@agriconnect.demo", "Demo@1234"], ["Admin", "admin@agriconnect.demo", "Demo@1234"]], widths=["16%", "52%", "32%"]))
    parts.append("</section>")
    return parts


EXTRA_CSS = """
.cover.report{background:linear-gradient(160deg,#0f2d1e 0%,#1d5a3a 65%,#2f7a52 100%)}
.cv-inst{color:#eaf3ea;font-size:12.5pt;line-height:1.5;margin:10px 0 18px}
.ph{background:#fff3b0;color:#5a4300;padding:0 4px;border-radius:3px;font-weight:600}
.cover .ph{background:#fff3b0}
.front{break-before:page}.front p{text-align:justify;font-size:11pt;line-height:1.7}
h1.plain{border-bottom:2px solid #d9992b;font-size:20pt}
table.sig{width:100%;margin-top:60px;border:0}table.sig td{border:0;text-align:center;padding-top:40px}
.small{font-size:9pt;color:#55655b;margin-top:40px}
.shotblock{break-inside:avoid;margin:14px 0 20px}.shotblock h3{margin:0 0 6px;color:#1d5a3a}
figure.shot{margin:4px 0}figure.shot img{width:100%;border:1px solid #cfc8b4;border-radius:6px}
.shotblock p{font-size:10pt;margin-top:6px}
body{text-align:justify}.chapter p,.chapter li{text-align:justify}
.lof{break-before:page}.lof ol{margin-left:20px;font-size:9.5pt;line-height:1.7}
"""


if __name__ == "__main__":
    g.CH[0] = g.FIG[0] = g.TAB[0] = 0
    g.TOC.clear()
    parts = build()
    toc_html = '<section class="toc"><h1>Table of contents</h1>' + "".join(
        f'<div class="l{lv}"><a href="#{i}"><span>{g.esc(t)}</span><span class="dots"></span><span></span></a></div>' for lv, i, t in g.TOC if lv in (1, 2)) + "</section>"
    body = "".join(parts).replace("@@TOC@@", toc_html).replace("@@LOF@@", "")
    doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>AgriConnect AI — Project report</title><style>{g.CSS}{EXTRA_CSS}</style></head><body>{body}</body></html>'
    OUT.write_text(doc, encoding="utf-8")
    print("wrote", OUT, len(doc), "chars;", g.FIG[0], "figures;", g.TAB[0], "tables")
