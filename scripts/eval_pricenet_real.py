"""Evaluates PriceNet on REAL Agmarknet history (Rice, Wheat; 4 markets each; weekly 2012-2016) and writes docs/evidence/pricenet_real.json."""
import json, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, "backend")
from app.pricenet import evaluate_and_forecast
df = pd.read_csv("data/real_prices_weekly.csv", parse_dates=["week"])
res = []
for (crop, market), g in df.groupby(["crop", "market"]):
    g = g.sort_values("week")
    out = evaluate_and_forecast(g["modal"].tolist(), [d.isocalendar().week for d in g["week"]])
    m = out["metrics"]
    row = {"crop": crop, "market": market, "state": g["state"].iloc[0], "weeks": out["n_weeks"], "chronos": out["chronos_used"], "weights": out["weights"], "beats_baseline": out["beats_baseline"],
           "mae": {k[:-4]: round(v, 2) for k, v in m.items() if k.endswith("_mae")}, "band_coverage": round(m["band_coverage"], 3), "origins": m["origins"]}
    res.append(row); print(crop, market, row["mae"], "cov", row["band_coverage"], "beats", row["beats_baseline"], flush=True)
summ = {"series": len(res), "ensemble_wins_vs_naive": sum(r["beats_baseline"] for r in res),
        "mean_mae": {k: round(sum(r["mae"][k] for r in res) / len(res), 2) for k in res[0]["mae"]},
        "mean_band_coverage": round(sum(r["band_coverage"] for r in res) / len(res), 3)}
Path("docs/evidence/pricenet_real.json").write_text(json.dumps({"source": "Agmarknet public archive 2012-2016 (historical)", "summary": summ, "series": res}, indent=1), encoding="utf-8")
print(summ)
