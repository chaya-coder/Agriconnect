# Win-defining feature plan — research-backed

_Prepared 30 Nov 2026. Research = web searches plus primary pages opened in Chrome (model cards, eNAM, Open-Meteo, UCI, CEDA). Estimates are the assistant's own._

## 1. What the research found

**Real pain points (evidence, with caveats)**
- Tomato has the second-highest post-harvest loss in India at about **11.6%** (NABCONS 2022); a NABARD report puts tomato 12.44%, onion 8.20%, potato 7.32%; a Cornell field study saw farmers lose ~11% of harvested tomatoes. NABARD also links **price volatility** (highest for onion, then tomato) to lack of storage and says value chains should be **demand-driven**. These figures come from different years and methods: treat them as ranges.
- **eNAM** (MicroSave 2019): ~5% of farmers had completed a transaction; assaying was manual (20–30 min per lot, ICAR-NAARM 2020) and 68% of surveyed farmers reported inadequate assaying labs; smallholders mostly sell right after harvest without grading.
- Collective selling helps modestly: a Guntur chilli study found FPO members got **2.11% higher prices and 39.14% higher annual agricultural income** (two FPOs only); critics note small, heterogeneous groups can end up selling below market.
- Selling decisions are an **optimal-stopping problem** (hold-or-sell cutoff, sell in pieces under risk aversion), but the literature is grain-focused; **no perishable-crop, forecast-driven decision tool turned up** in my search.
- Contract farming / pre-harvest buyer commitment gives price and sales certainty; a Columbia ICT-India paper *proposes* a matchmaking platform — proposal-stage, not an operating national system.
- Shill bidding is the most common and hardest auction fraud; features known to work are bidding ratio, early/last bidding, successive outbidding, winning ratio, bidder tendency.

**What eNAM already has (opened its site today)**: menu items for Kisan Rath (transport), FPO, Weather Forecast, Advance Demand/Supply, eNWR warehouse receipts, Platform of Platforms. The **Weather Forecast** page is a standalone state/APMC lookup — not connected to any selling decision. Clicking **Advance Demand** led to a **404 page** when I tried it. (Not exhaustive: I could not log in, so deeper features behind login were not seen.)
**Private players** (descriptions only): Ninjacart (B2B produce supply chain), DeHaat (direct institutional selling + inputs), AgroStar (inputs + advisory). I found no documentation of a net-income comparison, perishability-aware timing advice, or bid-integrity scoring in any of them — **not verified exhaustively**.

## 2. Free AI models and data that make it possible (verified)
| Need | Option | Licence / size / access | Notes |
|---|---|---|---|
| Price distribution forecast | **Amazon Chronos-Bolt Tiny** (`amazon/chronos-bolt-tiny`) | Apache-2.0; 8.65M params (~35 MB F32); ~363k downloads last month; **ungated** | Zero-shot, outputs **quantile forecasts** (ranges), runs on CPU |
| Weather risk | **Open-Meteo API** | Free, **no key**; CC BY 4.0; 10,000 calls/day non-commercial; precipitation probability, soil moisture, ET0, temperature; 16-day forecast. **Tested live for Shivamogga: HTTP 200** | Attribution required |
| Real market history | **CEDA Agmarknet portal** (agmarknet.ceda.ashoka.edu.in) | Source: DMI, Govt of India; has "Download Data" (prices + arrivals) | Replaces our synthetic seed; download needs the user's OK. data.gov.in has **no working API** for this resource |
| Bid-fraud detection | **UCI Shill Bidding dataset** (id 562) | CC BY 4.0; 6,321 labelled rows, 13 features, 537 KB | Validate an anomaly model; features map onto our bid data |
| Photo quality estimate | **SigLIP base** (`google/siglip-base-patch16-224`) zero-shot | Apache-2.0; ~0.2B params (~0.8 GB); **ungated** | Assistive grade estimate, **not a certification** |
| Local Kannada speech input | **AI4Bharat IndicConformer** | MIT; 22 languages; **gated on Hugging Face (needs the user's login/terms)**; needs NeMo | Alternative: Meta MMS (CC-BY-NC) — to be verified |

## 3. The six features (ranked by win value × feasibility)

### F1 — WaitWise: the "Accept now or wait?" advisor  ★ top pick
**Problem:** the hardest moment for a farmer is a bid on the table and a perishable crop. Apps show prices; none (in what I reviewed) weigh spoilage, weather and the live bid momentum against waiting.
**What it does:** on every bid, compares *accept now* (FairDeal net) with *wait N days* using: Chronos-Bolt quantile price forecast (e.g. P10/P50/P90) · crop shelf-life/spoilage curve (editable, seeded from NABARD/NABCONS loss ranges) · Open-Meteo rain probability for the next days (spoilage/transport risk) · our own bid arrival rate · an urgency slider ("I need cash"). Output: "Accept now: ₹X. Wait 4 days: expected ₹Y (range ₹a–₹b), 38% chance it beats today's best bid. **Suggestion: accept the best bid, or sell 60% now.**" Risk-averse "sell in pieces" follows the optimal-stopping literature.
**AI:** Chronos-Bolt Tiny (forecast) + decision logic (expected value with spoilage). The backend computes; KrishiSathi only explains.
**Fits our code:** extends `forecast.py`, `fairdeal.py`, the bidding room, the agent tool list. **Effort ~3–4 h.**
**Demo moment:** a rain-risk week flips the advice from "wait" to "accept now" live.
**Honest limits:** forecasts are uncertain; advice is an estimate, never guaranteed income. Needs real price history for credibility (CEDA download).

### F2 — KrishiPool: instant neighbour pooling for truckload bids
**Problem:** small farmers can't fill a buyer's truck; buyers want volume. eNAM has an FPO module (formal organisations); evidence shows collective selling gives modest gains.
**What it does:** detects nearby farmers (within R km) with the same crop and overlapping harvest dates, suggests a pool ("3 farmers within 12 km have 1.5 t of tomato; pooled 3.2 t unlocks a truckload bid"), farmers confirm on screen, buyers bid on the **pool lot**, proceeds split by quantity × grade, transport cost shared (FairDeal per member). No registration of a formal FPO needed.
**AI/algorithm:** geographic clustering + simple bin-packing for truck loads; optional fairness rule.
**Effort ~4–5 h** (new tables: pools, pool_members; split ledger). **Demo:** two farmers' lots merge, one bid, two payouts.
**Limits:** quality heterogeneity (use the weakest grade or weighted split); disputes need rules.

### F3 — DemandBoard: buyers post what they want; AI matches farmers; forward commitments
**Problem:** farmers don't know what to grow/sell; buyers can't secure supply. eNAM lists "Advance Demand/Supply", but the page I tried returned a 404.
**What it does:** verified buyers post requests (crop, qty, grade, delivery term, price band, needed-by). A **match score** (crop, harvest date, distance, grade, price vs forecast) notifies suitable farmers ("Bengaluru Fresh Mart wants 500 kg Grade-A tomato by 10 Dec at ₹2,150–2,300"). The farmer **commits** with one confirm; the buyer's wallet **places a hold** (no loans, no credit) so the commitment is real. A **supply–demand gap map** shows which crops are wanted but scarce ("grow what's wanted").
**AI:** ranking/matching model (start rule-based, upgrade to learned ranking); gap analysis. **Effort ~4–5 h.** **Limits:** needs enough buyers to be useful; legal framing = prototype only.

### F4 — TrustShield: AI integrity guardian + trust scores (answers the "shill bids" question with code)
**Problem:** both sides fear fake bids, non-payment and mis-described produce.
**What it does:** an unsupervised/semi-supervised model scores every bidder and listing using literature-proven features (bidding ratio, early/last bidding, successive self-outbidding, winning ratio, bidder tendency toward one seller). Admin gets a **risk queue with plain explanations**; farmers see a bid-integrity indicator ("looks normal / unusual pattern"); buyers and farmers earn a **Trust Score** (payment speed, 'as described' confirmations, cancellations). Validated on the **UCI Shill Bidding dataset** (report precision/recall honestly).
**AI:** Isolation Forest / one-class SVM + a gradient-boosted classifier on UCI data; graph feature for buyer–farmer affinity. **Effort ~3–4 h.**
**Limits:** it flags patterns, never accuses; collusion still needs KYC in production; our demo data is synthetic so claims about accuracy rest on UCI, not on our data.

### F5 — PassportQR: AI quality passport for every lot
**Problem:** quality is farmer-declared (disputes); eNAM assaying is slow and scarce. The problem statement lists a **QR produce passport and image processing** as optional innovations.
**What it does:** the farmer photographs the produce; SigLIP zero-shot (+ simple colour/blemish measures) estimates freshness/defects and **suggests a grade**, flagging a mismatch with the declared grade. A tamper-evident **QR passport page** (harvest date, place, photos with SHA-256 hash, estimated grade, bid history) lets the buyer verify on delivery in seconds. A delivery photo can be compared to the passport for dispute help.
**AI:** SigLIP base (Apache-2.0, ~0.8 GB download — needs approval). **Effort ~5 h.**
**Limits:** an **assistive estimate, not certification**; accuracy must be measured on a small hand-labelled set before any claim; lighting/camera variance.

### F6 — Mandi Pulse: net-price map
**What it does:** an OpenStreetMap map of markets coloured by **net price after transport**, with arrivals and the weather outlook per market ("sell at Kolar, not Bengaluru: +₹180/qtl after transport; rain Thu"). Visual, instantly understood by judges. **Effort ~2–3 h.** Lower uniqueness, high demo impact.

## 4. How they combine (the story)
Price discovery (live bidding) → **FairDeal** (what each bid really leaves) → **WaitWise** (accept or wait?) → **KrishiPool** (small farmers get truck-scale power) → **DemandBoard** (sell before harvest to a committed buyer) → **TrustShield + PassportQR** (both sides can trust the deal). *"Not just who pays most — the best decision, for both sides, with proof."*

## 5. Recommended plan (14 h left, submission 09:30)
1. **Tag the current build** (`git tag submission-candidate-1`) and develop on a `features` branch; merge only if all tests still pass. The working build must stay submittable.
2. **Tonight (≈10 h, in this order):** F1 WaitWise → F4 TrustShield → F2 KrishiPool. Each ships with backend tests, an E2E scenario and the "AI explanation" labels; Chronos and UCI validation are the two AI proofs judges can see.
3. **Roadmap slide (not built):** F3 DemandBoard, F5 PassportQR, F6 Mandi Pulse (+ real CEDA data, local IndicConformer).
4. **Needs your approval before I download:** Chronos-Bolt Tiny (~35 MB), UCI dataset (537 KB), CEDA price download, and — only if you choose F5 — SigLIP (~0.8 GB).

## 6. Sources
- Chronos-Bolt Tiny model card: https://huggingface.co/amazon/chronos-bolt-tiny
- Open-Meteo docs: https://open-meteo.com/en/docs
- UCI Shill Bidding dataset: https://archive.ics.uci.edu/dataset/562/shill+bidding+dataset
- CEDA Agmarknet portal: https://agmarknet.ceda.ashoka.edu.in/
- SigLIP model card: https://huggingface.co/google/siglip-base-patch16-224
- IndicConformer model card: https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual
- eNAM: https://enam.gov.in/web/ (Weather Forecast page; Advance Demand link)
- MicroSave eNAM report (2019): https://www.microsave.net/wp-content/uploads/2019/06/190624_eNAM-report.pdf · ICAR eNAM report (2020): https://krishi.icar.gov.in/jspui/bitstream/123456789/47667/1/2020_eNAM_Report.pdf
- NABARD, market vulnerabilities of horticulture crops: https://www.nabard.org/auth/writereaddata/tender/2709220841market-vulnerabilities-and-potential-of-horticulture-crop-in-india.pdf
- WRI India, tomato food loss trail: https://wri-india.org/sites/default/files/Tomato-trail-Tracking-food-loss-food-waste-Madhya-Pradesh.pdf
- Cornell TCI, post-harvest loss: https://tci.cornell.edu/?p=5823
- FPO price/income study snippets: https://ageconsearch.umn.edu (search results, abstracts only — not read in full)
- Contract-farming matchmaking proposal: https://csd.columbia.edu/sites/default/files/content/docs/ICT%20India/Papers/ICT_India_Working_Paper_47.pdf
- Shill bidding literature: https://arxiv.org/pdf/1906.04272 · https://arxiv.org/pdf/2204.02057
- Optimal-stopping / storage literature (grain-focused): https://ageconsearch.umn.edu/record/37602/files/confp06-08.pdf

_Research limits: web search covers US-indexed pages only; paywalled/login areas (eNAM after login, competitor apps) were not seen; several studies were read as abstracts/snippets; "no one else has this" is **not** claimed — only that I did not find these combined in what I reviewed._
