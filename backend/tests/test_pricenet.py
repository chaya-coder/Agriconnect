import numpy as np
import pytest

from app import pricenet, waitwise
from app.db import SessionLocal
from app.marketdata import seed_synthetic
from conftest import H, make_listing


def series(n=130, seed=1, amp=0.2):
    rng = np.random.default_rng(seed)
    woy = [(i % 52) + 1 for i in range(n)]
    y, d = [], 0.0
    for i in range(n):
        d = 0.85 * d + rng.normal(0, 0.03)
        y.append(2000 * (1 + amp * np.cos(2 * np.pi * (woy[i] - 24) / 52) + d))
    return y, woy


@pytest.fixture(autouse=True)
def no_external(monkeypatch):
    monkeypatch.setattr(pricenet, "chronos_available", lambda: False)         # deterministic: 4 local algorithms
    monkeypatch.setattr(waitwise, "rain_probabilities", lambda lat, lon, days=7: [0.7] * 7)
    pricenet._cache.clear()


def test_too_short_series_is_not_supported():
    out = pricenet.evaluate_and_forecast(*series(50), use_chronos=False)
    assert out["supported"] is False and "at least" in out["reason"]


def test_ensemble_structure_weights_and_band():
    y, woy = series()
    out = pricenet.evaluate_and_forecast(y, woy, use_chronos=False)
    assert out["supported"] and out["chronos_used"] is False
    assert set(out["models"]) == {"persist", "ets", "ridge", "hgb"}
    assert abs(sum(out["weights"].values()) - 1) < 1e-9 and all(w >= 0 for w in out["weights"].values())
    assert len(out["weeks"]) == 4
    for w in out["weeks"]:
        assert w["p10"] <= w["p50"] <= w["p90"] and w["p10"] >= 0
    m = out["metrics"]["origins"]
    assert m["weights"] > 0 and m["calibration"] > 0 and m["evaluation"] > 0               # three disjoint time-ordered folds
    assert 0 <= out["metrics"]["band_coverage"] <= 1


def test_baseline_is_shown_when_ensemble_does_not_win(monkeypatch):
    y, woy = series()
    out = pricenet.evaluate_and_forecast(y, woy, use_chronos=False)
    if not out["beats_baseline"]:
        assert all(w["p50"] == pytest.approx(out["last_price"]) for w in out["weeks"]) and "Naive" in out["shown"]
    else:
        assert out["shown"] == "PriceNet ensemble"


def test_no_leakage_future_values_do_not_change_earlier_predictions():
    y, woy = series()
    t = 100
    a = pricenet._ml_predict(np.array(y), np.array(woy), t)
    y2 = list(y)
    y2[t:] = [v * 3 for v in y2[t:]]                                                         # corrupt everything after the origin
    b = pricenet._ml_predict(np.array(y2), np.array(woy), t)
    assert np.allclose(a["ridge"], b["ridge"]) and np.allclose(a["hgb"], b["hgb"])
    assert np.allclose(pricenet._ets_predict(y, t), pricenet._ets_predict(y2, t))


def test_seasonal_signal_is_learned():
    out = pricenet.evaluate_and_forecast(*series(amp=0.3), use_chronos=False)
    assert out["metrics"]["ridge_mae"] < out["metrics"]["naive_mae"] * 1.25                  # a strong season is not worse than persistence by much


# ---------------- WaitWise ----------------
def fc(ratios, last=2000.0, halfw=0.04):
    return {"supported": True, "last_price": last, "shown": "PriceNet ensemble", "beats_baseline": True,
            "weeks": [{"h": i + 1, "p50": last * r, "p10": last * (r - halfw), "p90": last * (r + halfw)} for i, r in enumerate(ratios)]}


def test_perishable_with_flat_forecast_says_accept():
    a = waitwise.advise(2000, "Tomato", fc([1.0, 1.0, 1.0, 1.0]), 0.3, [0.2] * 7)
    assert a["action"] == "ACCEPT" and a["options"][0]["gain_pct"] < 0


def test_durable_crop_with_strong_rise_says_wait_or_split():
    a = waitwise.advise(2000, "Wheat", fc([1.04, 1.08, 1.12, 1.16], halfw=0.01), 0.0, [0.1] * 7)
    assert a["action"] in ("WAIT", "SPLIT") and a["best_wait"]["expected_net"] > 2000


def test_urgency_raises_the_bar_for_waiting():
    f = fc([1.02, 1.04, 1.06, 1.08], halfw=0.01)
    calm = waitwise.advise(2000, "Wheat", f, 0.0, [0.1] * 7)
    needy = waitwise.advise(2000, "Wheat", f, 1.0, [0.1] * 7)
    assert calm["action"] != "ACCEPT" and needy["action"] == "ACCEPT"


def test_rain_increases_spoilage_for_perishables():
    f = fc([1.0, 1.0, 1.0, 1.0])
    dry = waitwise.advise(2000, "Tomato", f, 0.3, [0.0] * 7)["options"][1]["spoilage_pct"]
    wet = waitwise.advise(2000, "Tomato", f, 0.3, [1.0] * 7)["options"][1]["spoilage_pct"]
    assert wet > dry


def test_missing_forecast_defaults_to_accept_and_says_why():
    a = waitwise.advise(2000, "Tomato", None)
    assert a["action"] == "ACCEPT" and a["supported"] is False and "No reliable price forecast" in a["reason"]


def test_weather_outage_is_handled(monkeypatch):
    monkeypatch.setattr(waitwise, "rain_probabilities", lambda *a, **k: [])
    a = waitwise.advise(2000, "Tomato", fc([1.0] * 4), 0.3, [])
    assert "Weather unavailable" in a["rain_source"]


# ---------------- API ----------------
def test_waitwise_endpoint_owner_only_and_needs_bids(client, farmer, buyers):
    f, ft = farmer
    with SessionLocal() as db:
        seed_synthetic(db, weeks=104)
        db.commit()
    li = make_listing(client, ft)
    assert client.get(f"/api/listings/{li['id']}/waitwise", headers=H(ft)).status_code == 409          # no bids yet
    b, tk = buyers[0]
    client.post(f"/api/listings/{li['id']}/bids", json={"term": "PICKUP", "price": 2100, "quantity_kg": 1000}, headers=H(tk))
    assert client.get(f"/api/listings/{li['id']}/waitwise", headers=H(tk)).status_code == 403            # buyers cannot
    r = client.get(f"/api/listings/{li['id']}/waitwise?urgency=0.2", headers=H(ft))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["action"] in ("ACCEPT", "WAIT", "SPLIT") and d["label"].startswith("Estimate") and d["best_bid"]["buyer"]
    assert d["forecast"]["data_label"] == "Demo seed"                                                       # honest data label
    other = client.post("/api/auth/buyer/register", json={"name": "Other Buyer", "email": "other@example.com", "password": "StrongPass1", "buyer_type": "retailer"})
    assert client.get(f"/api/listings/{li['id']}/waitwise", headers=H(other.json()["token"])).status_code == 403


def test_forecast_endpoint_and_evidence(client, farmer):
    f, ft = farmer
    with SessionLocal() as db:
        seed_synthetic(db, weeks=104)
        db.commit()
    r = client.get("/api/pricenet/forecast?crop=Tomato&market=Bengaluru", headers=H(ft))
    d = r.json()
    assert r.status_code == 200 and d["supported"] and d["label"] == "Forecast" and len(d["weeks"]) == 4
    assert client.get("/api/pricenet/forecast?crop=Tomato&market=Nowhere", headers=H(ft)).json()["supported"] is False
    assert client.get("/api/pricenet/forecast?crop=Tomato&market=Bengaluru").status_code in (401, 403)
    ev = client.get("/api/pricenet/evidence").json()
    assert ev["available"] and "real Agmarknet" in ev["label"] and ev["summary"]["series"] == 8
