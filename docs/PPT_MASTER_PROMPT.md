# MASTER PROMPT — AgriConnect AI presentation (paste into any slide-generation tool or AI assistant)

> Tool-neutral: works for PowerPoint, Google Slides, Canva, Gamma, Beautiful.ai, Keynote, or any AI deck generator. Replace the three `[TEAM …]` placeholders before presenting. Every number below comes from the project's own test evidence; do not invent others.

---

## ROLE AND GOAL
You are a senior presentation designer and agri-tech storyteller. Create a **14-slide, 16:9** deck titled **"AgriConnect AI — Farmers trade directly, fairly"** for a university hackathon jury (CS&E, JNN College of Engineering, Shivamogga). The audience is mixed: faculty, engineers and non-technical judges. The deck must be **professional, colourful, calm and easy on the eyes**, with **large readable type**, **one idea per slide**, and **diagrams, charts and icons instead of paragraphs**. Maximum **28 words of body text per slide** (speaker notes carry the detail). Write a **30–60 word speaker note** for every slide.

## VISUAL SYSTEM (use consistently on every slide)
- **Palette:** Forest green `#1D5A3A` (primary), deep green `#123524` (title backgrounds), warm amber `#D9992B` (accent / highlights), leaf tint `#EEF5EE` (card backgrounds), cream `#FAF8F1` (slide background), sky blue `#2F5D8A` (data / secondary), terracotta `#A83A2B` (warnings only), ink `#1B2A22` (text). Contrast of text on every background must be at least 4.5:1.
- **Fonts (max two):** headings in a friendly serif (Georgia, Fraunces or Merriweather); body in a clean sans (Segoe UI, Figtree, Calibri or Inter). Titles 36–44 pt, body 20–24 pt, captions never below 14 pt. Sentence case, left-aligned (centre only the title slide).
- **Layout:** 12-column grid, 0.6 in margins, 8-pt spacing scale, cards with 12 px rounded corners and a thin 1 px border, **no heavy drop shadows, no clip-art, no stock-photo collage, no gradients except the title slide**. Align every card edge to the grid — nothing may look uneven. Leave at least 30 % empty space.
- **Icons:** one consistent line-icon set (Lucide / Feather / Material Symbols, 2 px stroke) in green or amber. Use icons to label every card.
- **Charts:** flat, 2–3 colours from the palette, direct value labels, no 3-D, no chart junk, clear one-sentence takeaway as the chart title (e.g. "The highest bid was not the best deal").
- **Motion:** subtle fade or slide-in only; never animate text letter-by-letter.
- Footer on every slide except the title: "AgriConnect AI · github.com/chaya-coder/Agriconnect" (left) and slide number (right).

## HONESTY RULES (non-negotiable)
Label clearly where relevant: **"Simulated OTP"**, **"Payment sandbox — no real money"**, **"Demo-seed market data"**, **"Machine-translated, unreviewed"**, **"Estimate — not guaranteed"**. Never claim real SMS, real payments, a production launch, or that the product is the only one of its kind. Say "we combine four ideas we did not find together" instead.

## SLIDE-BY-SLIDE SPECIFICATION

**1. Title** — Dark-green background, amber accent line. Title: "AgriConnect AI". Subtitle: "Farmers trade directly, fairly — live bidding, honest numbers, in your language." Small line: "[TEAM NAMES + USNs] · Guide: [GUIDE NAME] · Dept. of CS&E, JNNCE · [YEAR]". Icon: sprout inside a rounded square.

**2. The problem** — Title: "Farmers sell far below what buyers pay." Three icon cards: *Middlemen take a cut* · *Prices are hard to see* · *Apps speak English only*. One-line source note: "Problem statement, CS&E JNNCE". No invented statistics.

**3. Our answer: one platform, four roles** — Diagram: central "AgriConnect AI" hub with Farmer, Buyer, Company, Admin around it; one verb on each arrow (list · bid · supply · verify). Caption: "Free for farmers. No payment gateway. No paid API."

**4. How a trade works** — Horizontal 5-step flow with icons: List crop → Live bidding → Accept best → Pay from wallet → Delivered & confirmed. Under it, a thin bar: "Every step is one safe database transaction." Small badge: "Wallet = sandbox".

**5. FairDeal — the hero feature** — Title: "The highest bid is not always the best deal." Grouped bar chart for four bids (Nashik ₹2,400 deliver; Davangere ₹2,300 deliver; Mysuru ₹2,280 deliver; Bengaluru ₹2,250 pick-up): bid price vs "farmer keeps per quintal". Highlight the bar pair where the price rank and net rank differ. One line: "net = price × qty − transport − handling." Badge: "Estimate".

**6. WaitWise + PriceNet — accept now or wait?** — Left: mock "decision card" with three tiles (Accept now ₹/qtl · Best wait option with range · Suggestion). Right: small stacked diagram "4 algorithms + a pretrained model → learned weights → honest price range". Evidence line: "On real government price history: beat the 'stays the same' baseline on 6 of 8 series."

**7. TrustShield — can we trust this bid?** — Diagram: 4 detectors (Isolation Forest, One-Class SVM, Local Outlier Factor, Gradient Boosting) → combined risk score 0–100 → admin queue + "Check this bid" badge. Right: bar chart of held-out accuracy (ROC-AUC 0.99; F1 0.87). Footnote: "Validated on 6,321 labelled auction records (UCI). A flag is a signal, not an accusation."

**8. KrishiPool — small farmers, truckload power** — Diagram: three small lots (600 / 900 / 700 kg) merge into one truckload lot → one buyer bid → split by quantity × grade, transport shared. Caption: "Nobody sells below their own minimum price."

**9. KrishiSathi — a voice agent that cannot invent numbers** — Pipeline icons: Speak or type → understand → backend tool → numbers from code → answer in your language → confirm tap before any action. Right: horizontal bar chart of UI translation coverage across languages (use the project's coverage numbers; mark "machine-translated, unreviewed"). Badge: "22 languages + English".

**10. Architecture (simple)** — Five stacked layers with 3 icons each: Browser (Next.js · React · Tailwind) · API (FastAPI · WebSocket) · Services (bidding · wallet · FairDeal · forecast · agent) · PostgreSQL (row locks · ledgers) · Free local AI (NLLB translate · MMS voice · Chronos forecast).

**11. Integrity & security** — 2×3 icon grid: *Row locks — no double wins* · *Append-only ledgers* · *Signed payment callbacks (HMAC)* · *OTP hashed, 5 tries, cooldown* · *Role + owner checks everywhere* · *AI never acts without a confirm tap*. Highlight: "400 simultaneous bids → 0 server errors, integrity intact."

**12. Quality: tested like a product** — Bar chart of test counts (backend pytest · end-to-end browser · accessibility scans) using the numbers from the project's latest evidence (see "NUMBERS" below). Right: a tick list — *Stress & concurrency* · *Security red-team* · *Accessibility WCAG 2 AA* · *360 px phones*. Footer: "Bugs found and fixed: [FINAL BUG COUNT]".

**13. Honest limits & roadmap** — Two columns. Left "Simulated today": SMS OTP · payments · demo market feed · unreviewed translations. Right "Next": real SMS + escrow · KYC · native-reviewed translations · DemandBoard · PassportQR · Mandi Pulse map. Tone: confident, transparent.

**14. Demo & thank you** — Left: 4-step mini demo path (Farmer lists → buyers bid → FairDeal + WaitWise → accept & pay). Right: QR code to **github.com/chaya-coder/Agriconnect**. Large "Thank you · Questions?" Placeholder line: "[TEAM NAMES]".

## NUMBERS TO USE (from project evidence — keep exact)
- Tables: 16 · Languages: 22 scheduled + English (19 machine-translated; Bodo, Dogri, Konkani show a labelled Hindi fallback).
- Load test: 400 concurrent bids → 118 accepted, 282 correctly rejected by the ladder rule, 0 server errors.
- FairDeal worked example (1,000 kg tomatoes, Shivamogga): see slide 5 bids.
- Test counts: use the final figures printed in `docs/TEST_REPORT.html` / `STATUS.md` at presentation time.

## FINAL CHECKLIST BEFORE EXPORT
1. Every slide has one message and ≤ 28 words. 2. Alignment: all cards snap to the grid, equal gutters, no text touching a border. 3. Colour contrast ≥ 4.5:1 and no colour-only meaning. 4. Same icon style, same card style, same chart style. 5. Placeholders `[TEAM …]` filled. 6. Export a PDF copy for backup and check it at 360×640 phone preview and on a projector (large fonts).
