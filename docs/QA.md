# Judge Q&A — honest answers

**How is this different from eNAM?** eNAM is a government mandi-linked trading portal tied to registered APMC markets and licensed traders. AgriConnect is a prototype of *direct* farmer-to-buyer listings with a transparent live order book, a net-income view (FairDeal) that accounts for transport and quantity, a voice agent in Indian languages, and loyalty points + an equipment store. We do not claim it replaces eNAM or that it is unique; the point is farmer-side decision support and zero fees for farmers.

**Fake listings?** Buyers and companies are admin-verified before they can bid, chat or publish offers; farmers register by OTP (simulated here — a real SMS provider would be added). Quality is **farmer-declared** and shown as such; buyers confirm "as described" at delivery, which feeds points and a record. Admins can hide listings, void bids and suspend users, all with a reason in the audit log.

**Shill bids (fake bids to push prices)?** Only verified buyers can bid; a buyer cannot bid on their own listing (checked server-side); bids only go up and cannot be withdrawn; every bid revision is kept in the history; admins can void a bid with a recorded reason; the blind order book hides rival names from buyers. Residual risk: collusion between a farmer and a "buyer" — mitigated in production by KYC and payment-before-accept limits, not solved in this prototype.

**Non-payment?** Accepting a bid creates a transaction that expires after 24 h unpaid (listing can be relisted), the buyer pays from a prepaid wallet (no credit), and cancellation after payment refunds the wallet. Funds are not released outside the ledger. Real settlement/escrow to a bank is out of scope (no payment gateway was allowed).

**Quality disputes?** Prototype scope: farmer-declared grade, photos, chat, and a buyer "as described" confirmation. A real deployment needs independent grading or assaying and a dispute process.

**Logistics?** Each bid states **buyer pickup** or **farmer delivers**; FairDeal estimates transport with a straight-line distance × editable rate (clearly an estimate). We do not book trucks.

**What if the AI is wrong?** The agent does not calculate: numbers come from backend tools (prices, FairDeal, points) and are inserted verbatim; wrong answers are limited to intent detection, which shows what it understood and asks again on low confidence. It cannot publish, bid, accept, redeem or pay without an on-screen confirmation, and every turn is logged. It works with no LLM at all; a local model is optional.

**What is simulated?** OTP (no SMS), payments (in-app sandbox with signed callbacks, no gateway), market prices (synthetic demo seed, labelled), distances (straight-line), translations (machine-translated, unreviewed; three languages have no free model). Everything else — bids, ledgers, transactions, points, FairDeal, forecasts, admin actions — runs for real against PostgreSQL.

**Is the forecast reliable?** It is evaluated with time-ordered validation against a naive baseline and the screen says when the baseline wins (it does for flat crops like rice and wheat). On demo data the numbers prove the pipeline, not the market.

**Business model?** Farmers stay free. Revenue ideas: small buyer-side transaction fee, company-sponsored offers and featured placement in the equipment store, premium analytics for wholesalers.

**Can the team explain the code?** Yes — one-page explanations per core flow are in `docs/explain/`.
