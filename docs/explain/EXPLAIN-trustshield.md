# Flow: TrustShield

**Files:** `backend/app/trustshield.py`, `routes_trust.py`, `frontend/src/components/TrustShieldPanel.tsx`, `FairDeal.tsx` (badge), `backend/tests/test_trustshield.py`, `scripts/eval_trustshield.py`, `data/uci_shill_bidding.csv`

**Problem:** shill bidding (fake bids that push the price up) is the hardest auction fraud.

**Features (3, unambiguous and transferable):** Bidder_Tendency (share of a bidder's bids that go to one seller), Bidding_Ratio (share of a lot's bids placed by this bidder), Successive_Outbidding (bidding again straight after its own bid).

**Four detectors:** Isolation Forest, One-Class SVM and Local Outlier Factor (unsupervised, fitted on normal bidders only) and Gradient Boosting (supervised). Scores become percentiles; a logistic-regression stacking layer trained on a validation split learns the weights; the threshold maximises F1 on that split.

**Measured on UCI (6,321 labelled records, 807 auctions, held out by auction):** ensemble ROC-AUC 0.993, F1 0.87; Gradient Boosting alone F1 0.91 - the supervised model is slightly better on this dataset, and we say so. These are NOT measurements of AgriConnect.

**Platform use:** features are computed from our bids; a flag needs at least 2 bids on the lot **and** at least one plain-language reason (for example "raised its own bid 4 times in a row"), otherwise the result is LOW - no unexplained flags. The admin sees a risk queue and can mark Cleared / Watch / Escalate (audited); the farmer sees "Bid looks genuine" or "Check this bid" with the reason, plus a buyer Trust Score.

**Trust Score:** a transparent Beta-smoothed share of good outcomes (prior 3 good + 1 bad, so newcomers start at 75 and are labelled "New"). Buyers: paid and not expired; farmers: completed and "as described".

**Honest limits:** UCI is eBay-style; a small marketplace makes some legitimate patterns look dense, so flags are signals for human review; production needs KYC.
