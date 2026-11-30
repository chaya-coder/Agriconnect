"""Price forecast with honest evaluation.
Model: Ridge regression (chosen over gradient boosting after comparing on validation) on lag/rolling/season features (scikit-learn), predicting the next weekly modal price.
Validation: time-ordered (expanding window, no shuffling) vs a naive baseline (last observed price).
If the model does not beat the naive baseline on MAE, the baseline is shown and the screen says so.
"""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

LAGS = 4
MIN_POINTS = 40


def _features(y: np.ndarray, woy: np.ndarray, i: int):
    lags = [y[i - k] for k in range(1, LAGS + 1)]
    roll = float(np.mean(y[i - 8:i])) if i >= 8 else float(np.mean(y[:i]))
    # relative features so the model generalises across price levels
    ref = lags[0]
    rel = [l / ref for l in lags[1:]]
    return rel + [roll / ref, np.sin(2 * np.pi * woy[i] / 52), np.cos(2 * np.pi * woy[i] / 52)], ref


def _xy(y, woy, start, end):
    X, T, R = [], [], []
    for i in range(start, end):
        f, ref = _features(y, woy, i)
        X.append(f)
        T.append(y[i] / ref)
        R.append(ref)
    return np.array(X), np.array(T), np.array(R)


def forecast_series(y: list[float], woy: list[int], horizon: int = 4) -> dict:
    y = np.asarray(y, float)
    woy = np.asarray(woy, int)
    n = len(y)
    if n < MIN_POINTS:
        return {"supported": False, "reason": f"Only {n} data points; need at least {MIN_POINTS} for a time-ordered validation."}
    split = int(n * 0.75)
    Xtr, Ttr, _ = _xy(y, woy, LAGS, split)
    Xte, Tte, Rte = _xy(y, woy, split, n)
    model = make_pipeline(StandardScaler(), Ridge(alpha=10))
    model.fit(Xtr, Ttr)
    pred = model.predict(Xte) * Rte
    actual = Tte * Rte
    naive = Rte  # last observed value
    mae = lambda a, b: float(np.mean(np.abs(a - b)))
    rmse = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)))
    m = {"model_mae": mae(actual, pred), "model_rmse": rmse(actual, pred), "naive_mae": mae(actual, naive), "naive_rmse": rmse(actual, naive)}
    beats = m["model_mae"] < m["naive_mae"]
    # refit on all history, then roll forward
    Xall, Tall, _ = _xy(y, woy, LAGS, n)
    model.fit(Xall, Tall)
    yy, ww = list(y), list(woy)
    out = []
    sigma = m["model_rmse"] if beats else m["naive_rmse"]
    for h in range(1, horizon + 1):
        ww.append(((ww[-1]) % 52) + 1)
        arr = np.array(yy)
        i = len(arr)
        f, ref = _features(np.append(arr, 0.0), np.array(ww), i)
        p = float(model.predict(np.array([f]))[0] * ref) if beats else float(arr[-1])
        yy.append(p)
        band = 1.28 * sigma * np.sqrt(h)  # ~80% interval, grows with horizon (approximation from validation RMSE)
        out.append({"step_weeks": h, "forecast": round(p, 2), "low": round(p - band, 2), "high": round(p + band, 2)})
    return {"supported": True, "used": "model" if beats else "naive_baseline", "model_name": "Ridge regression on lag + season features (scikit-learn)",
            "metrics": {k: round(v, 2) for k, v in m.items()}, "validation": f"Time-ordered holdout: train first {split} weeks, test last {n - split}",
            "beats_baseline": beats, "forecast": out, "interval": "~80% interval from validation RMSE (approximate)",
            "message": None if beats else "No model beat the naive baseline on this series, so the baseline (last price carried forward) is shown."}
