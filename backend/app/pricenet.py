"""PriceNet: our own price-range model = stack of four different algorithms, evaluated honestly.

Base models (each predicts the weekly modal price 1..4 weeks ahead):
  0. persistence ("persist": last price carried forward) - a stacked member and also the baseline we must beat
  1. damped-trend exponential smoothing ("ets")           statsmodels Holt damped trend
  2. Ridge on lag + season features ("ridge")             scikit-learn
  3. HistGradientBoosting on the same features ("hgb")    scikit-learn
  4. Chronos-Bolt Tiny, pretrained time-series model ("chronos")  optional local service; skipped (and labelled) when it is not running
Combination: non-negative least-squares stacking weights learned on out-of-sample predictions (rolling origin), never on the evaluation fold.
Range: split-conformal band (P10 / P50 / P90) from calibration residuals per horizon.
Honesty: rolling-origin evaluation split in three time-ordered folds (weights | calibration | evaluation); every number reported comes from the evaluation fold and is compared with the naive baseline (last price). If the ensemble does not beat the baseline on MAE the baseline is returned and says so.
"""
import os
import threading
import warnings

import httpx
import numpy as np
from scipy.optimize import nnls
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

H = 4
LAGS = 4
MIN_POINTS = 90
EVAL_WEEKS = 100
STEP = 2
CHRONOS_URL = os.environ.get("CHRONOS_URL", "http://127.0.0.1:8002")
MODEL_NAMES = ["persist", "ets", "ridge", "hgb", "chronos"]
_cache: dict = {}
_lock = threading.Lock()


def _feat(y, woy, t, h):
    """features known at origin t (history y[:t]) for the target week t+h-1."""
    last = y[t - 1]
    lags = [y[t - 1 - k] / last for k in range(1, LAGS)]
    roll = float(np.mean(y[max(0, t - 8):t])) / last
    tw = (woy[t - 1] + h - 1) % 52
    return lags + [roll, np.sin(2 * np.pi * tw / 52), np.cos(2 * np.pi * tw / 52)]


def _train_xy(y, woy, t, h):
    X, T = [], []
    for s in range(LAGS + 8, t - h + 1):   # origins whose target y[s+h-1] is known before t
        X.append(_feat(y, woy, s, h))
        T.append(y[s + h - 1] / y[s - 1])
    return np.array(X), np.array(T)


def _ml_predict(y, woy, t):
    out = {"ridge": np.zeros(H), "hgb": np.zeros(H)}
    last = y[t - 1]
    for h in range(1, H + 1):
        X, T = _train_xy(y, woy, t, h)
        xf = np.array([_feat(y, woy, t, h)])
        r = make_pipeline(StandardScaler(), Ridge(alpha=10)).fit(X, T)
        g = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.08, max_depth=3, min_samples_leaf=8, random_state=0).fit(X, T)
        out["ridge"][h - 1] = r.predict(xf)[0] * last
        out["hgb"][h - 1] = g.predict(xf)[0] * last
    return out


def _ets_predict(y, t):
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    hist = np.asarray(y[:t], float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            fit = ExponentialSmoothing(hist, trend="add", damped_trend=True, initialization_method="estimated").fit()
            ets = np.asarray(fit.forecast(H), float)
        except Exception:
            ets = np.repeat(hist[-1], H)
    return ets


def chronos_available() -> bool:
    try:
        return httpx.get(f"{CHRONOS_URL}/health", timeout=1.5).status_code == 200
    except Exception:
        return False


def _chronos_batch(contexts: list[list[float]]):
    r = httpx.post(f"{CHRONOS_URL}/predict", json={"contexts": contexts, "horizon": H}, timeout=120)
    r.raise_for_status()
    d = r.json()
    return np.array(d["p50"]), np.array(d["p10"]), np.array(d["p90"])


def _origins(n):
    first = max(n - min(EVAL_WEEKS, n // 2), LAGS + 8 + 30)
    return list(range(first, n - H + 1, STEP))


def evaluate_and_forecast(y: list[float], woy: list[int], use_chronos: bool = True) -> dict:
    y = np.asarray(y, float)
    woy = np.asarray(woy, int)
    n = len(y)
    if n < MIN_POINTS:
        return {"supported": False, "reason": f"Only {n} weekly points; PriceNet needs at least {MIN_POINTS} for a time-ordered evaluation."}
    chronos_on = use_chronos and chronos_available()
    models = MODEL_NAMES if chronos_on else [m for m in MODEL_NAMES if m != "chronos"]
    origins = _origins(n)
    P = {m: [] for m in models}
    A, N = [], []
    ctxs = [list(y[max(0, t - 256):t]) for t in origins]
    chron = None
    if chronos_on:
        try:
            chron = _chronos_batch(ctxs)[0]
        except Exception:
            chronos_on, models = False, [m for m in models if m != "chronos"]
            P.pop("chronos", None)
    for i, t in enumerate(origins):
        ml = _ml_predict(y, woy, t)
        P["ridge"].append(ml["ridge"])
        P["hgb"].append(ml["hgb"])
        P["ets"].append(_ets_predict(y, t))
        P["persist"].append(np.repeat(y[t - 1], H))
        if chronos_on:
            P["chronos"].append(chron[i])
        A.append(y[t:t + H])
        N.append(np.repeat(y[t - 1], H))
    A, N = np.array(A), np.array(N)
    P = {m: np.array(v) for m, v in P.items()}
    m = len(origins)
    k, kc = int(m * 0.4), int(m * 0.3)
    wi, ci, ei = slice(0, k), slice(k, k + kc), slice(k + kc, m)
    # --- stacking weights (non-negative, sum to 1) on the first fold, in ratio space so all price levels weigh equally
    M = np.stack([(P[m][wi] / N[wi]).ravel() for m in models], axis=1)
    w, _ = nnls(M, (A[wi] / N[wi]).ravel())
    w = w / w.sum() if w.sum() > 0 else np.ones(len(models)) / len(models)
    w = 0.5 * w + 0.5 * np.ones(len(models)) / len(models)     # shrink toward the equal average: robust when folds are short (forecast-combination puzzle)
    ens = sum(wk * P[m] for wk, m in zip(w, models))
    # --- conformal half-width per horizon (80% two-sided) from the calibration fold
    resid_c = np.abs(A[ci] - ens[ci]) / N[ci]
    q = np.array([np.quantile(resid_c[:, h], 0.8) for h in range(H)])
    mae = lambda pred, sl: float(np.mean(np.abs(A[sl] - pred[sl])))
    metrics = {"ensemble_mae": mae(ens, ei), "naive_mae": mae(N, ei), **{f"{mm}_mae": mae(P[mm], ei) for mm in models}}
    cover = float(np.mean(np.abs(A[ei] - ens[ei]) / N[ei] <= q))
    metrics["band_coverage"] = cover
    metrics["origins"] = {"weights": k, "calibration": kc, "evaluation": m - k - kc}
    beats = metrics["ensemble_mae"] < metrics["naive_mae"]
    best_single = min(models, key=lambda mm: metrics[f"{mm}_mae"])
    # --- final forecast from the latest origin
    t = n
    ml = _ml_predict(y, woy, t)
    fin = {"ridge": ml["ridge"], "hgb": ml["hgb"], "ets": _ets_predict(y, t), "persist": np.repeat(y[-1], H)}
    if chronos_on:
        try:
            c50, c10, c90 = _chronos_batch([list(y[-256:])])
            fin["chronos"] = c50[0]
        except Exception:
            pass
    use = [m for m in models if m in fin]
    wu = np.array([w[models.index(m)] for m in use])
    wu = wu / wu.sum() if wu.sum() > 0 else np.ones(len(use)) / len(use)
    p50 = sum(wk * fin[m] for wk, m in zip(wu, use))
    shown = p50 if beats else np.repeat(y[-1], H)
    half = q * y[-1]
    weeks = [{"h": h + 1, "p50": float(shown[h]), "p10": float(max(shown[h] - half[h], 0)), "p90": float(shown[h] + half[h])} for h in range(H)]
    return {"supported": True, "weeks": weeks, "last_price": float(y[-1]), "models": use, "weights": {m: float(x) for m, x in zip(use, wu)},
            "metrics": metrics, "beats_baseline": bool(beats), "best_single": best_single, "shown": "PriceNet ensemble" if beats else "Naive baseline (last price)",
            "chronos_used": "chronos" in use, "n_weeks": int(n)}


_compute = threading.Semaphore(2)          # at most two trainings at once: the endpoint cannot be used to saturate the CPU
_key_locks: dict = {}


def cached_forecast(key, y, woy, use_chronos=True):
    sig = (key, len(y), round(float(y[-1]), 2), use_chronos)
    with _lock:
        if sig in _cache:
            return _cache[sig]
        klock = _key_locks.setdefault(sig, threading.Lock())
    with klock:                              # single flight: concurrent first requests for the same series train once
        with _lock:
            if sig in _cache:
                return _cache[sig]
        with _compute:
            out = evaluate_and_forecast(y, woy, use_chronos)
        with _lock:
            _cache[sig] = out
            _key_locks.pop(sig, None)
    return out
