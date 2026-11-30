# Flow: PriceNet + WaitWise

**Files:** `backend/app/pricenet.py`, `waitwise.py`, `routes_pricenet.py`, `forecast_service/service.py`, `frontend/src/components/PriceNetCard.tsx`, `WaitWise.tsx`, `backend/tests/test_pricenet.py`, `scripts/eval_pricenet_real.py`

**PriceNet = our own model.** Five members predict the weekly modal price 1-4 weeks ahead: persistence (last price), damped-trend ETS (statsmodels), Ridge and HistGradientBoosting on lag/season features (scikit-learn), and Chronos-Bolt Tiny (pretrained, run by a small local service on port 8002; skipped and labelled when it is not running).
1. **Rolling origin:** at every 2nd week of the last ~100 weeks the models are refitted on the past only and predict the next 4 weeks (no future data - a test corrupts the future and checks nothing changes).
2. **Three disjoint time-ordered folds:** 40% fit the stacking weights (non-negative least squares, shrunk 50% toward the equal average because folds are short), 30% calibrate the conformal band (80th percentile of absolute errors per horizon), 30% are the **evaluation** fold - every reported number comes from weeks the combination never saw.
3. **Honest output:** if the combination does not beat the naive baseline on MAE, the baseline is shown and labelled. Real result on 8 government Agmarknet series (rice, wheat, 2012-2016): beat baseline 6 of 8; mean band coverage 70% against the 80% target (reported as is).

**WaitWise** turns the forecast into a decision for a farmer holding a bid: `expected_net(d) = net_now x price_ratio(d) x (1 - spoilage(d)) - storage x d` for d = 3, 7, 14, 21, 28 days. `net_now` is the best FairDeal net per quintal; `price_ratio` comes from PriceNet P50 (interpolated); spoilage is a labelled per-crop daily rate raised by rainy days from the free Open-Meteo forecast (no key; if it is down the advice says rain is not included); the chance of beating today comes from the PriceNet band. The farmer's urgency slider raises the gain needed before waiting is advised (3% + 12% x urgency). Output: ACCEPT, SPLIT (sell ~60% now) or WAIT, with the reason. Estimate only - spoilage and storage are assumptions, not measurements.

**Why it is credible:** time-ordered evaluation, a baseline that must be beaten, a band whose real coverage is measured, no hidden numbers (all from the backend), and free everywhere.
