# Flow: market intelligence and forecast

**Files:** `backend/app/marketdata.py`, `forecast.py`, `routes_market.py`, `frontend/src/app/market/page.tsx`, `backend/app/routes_analytics.py`

## Data (honest)
- `market_prices` holds weekly modal/min/max prices and arrivals per crop × market with a `source` string. The bundled data is a **synthetic demo seed** (seasonal pattern + autocorrelated noise around realistic levels) and is labelled **"Demo seed"** on every screen. `load_csv` ingests a real Agmarknet / data.gov.in CSV (free API key required, not available here).
- **Demand trend**: arrivals from the dataset (supply side) plus **platform listing/bid activity as a proxy**, labelled "Proxy" — it is a small sample, not national demand. If a dataset has no arrivals column, the demand forecast says so instead of inventing one.

## Forecast
- Model: **Ridge regression** on the last 4 weekly prices (as ratios), an 8-week rolling mean and week-of-year sin/cos, predicting next-week price; rolled forward 4 weeks. Chosen over gradient boosting after comparing both on the same validation (boosting lost on these short series).
- **Validation is time-ordered** (train on the first 75 %, test on the last 25 %; never shuffled) and compared with a **naive baseline** (last observed price carried forward). MAE and RMSE for both are shown on screen.
- **If the model does not beat the baseline on MAE, the baseline is shown and the screen says so.** On the demo seed the model wins for seasonal volatile crops (tomato, onion, sugarcane) and loses for flat ones (rice, wheat, cotton) — the UI reports exactly that.
- Uncertainty: an ~80 % band from the validation RMSE, widening with √horizon (an approximation, stated as such). Output is labelled **Forecast**, never a guarantee.

## Recommendation
Markets are ranked by *latest modal price − estimated transport* (straight-line distance from the farmer's profile × rate). With no location it ranks by price and says transport is excluded.

## Charts and reports
Dashboards (`/dashboard`, `/buyer`, `/admin`, `/company`, `/wallet`, `/rewards`) and `/reports` draw Chart.js charts from `/api/analytics/*`, computed from live rows; every chart has a text alternative and a hidden data table. `/reports` prints to PDF and exports CSV. Tests: `test_analytics.py` (chart series equal the ledgers), E8.
