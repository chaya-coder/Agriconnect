"""Builds data/real_prices_weekly.csv from the public Agmarknet archive (Rice, Wheat; 2012-2016): weekly median modal price for the 4 best-covered markets per crop.
Source: Directorate of Marketing & Inspection (agmarknet.gov.in), public archive github.com/iancovert/Agmarknet (2008-2017). Historical, not live."""
import pandas as pd
from pathlib import Path
RAW = Path("data/raw/agm"); out = []
COLS = ["State Name", "District Name", "Market Name", "Variety", "Group", "Arrivals", "Min Price", "Max Price", "Modal Price (Rs./Quintal)", "Reported Date"]
for crop in ["Rice", "Wheat"]:
    df = pd.concat([pd.read_csv(f, header=None, names=COLS) for f in sorted(RAW.glob(f"{crop}_*.csv"))])
    df["date"] = pd.to_datetime(df["Reported Date"], format="%d %b %Y", errors="coerce")
    df = df.dropna(subset=["date"]); df = df[df["Modal Price (Rs./Quintal)"] > 0]
    df["wk"] = df["date"].dt.to_period("W").dt.start_time
    cover = df.groupby(["State Name", "Market Name"])["wk"].nunique().sort_values(ascending=False)
    for (st, mk), n in cover.head(4).items():
        s = df[(df["State Name"] == st) & (df["Market Name"] == mk)].groupby("wk")["Modal Price (Rs./Quintal)"].median().reset_index()
        s.columns = ["week", "modal"]; s["crop"] = crop; s["market"] = mk; s["state"] = st; out.append(s)
        print(crop, st, mk, len(s), "weeks")
r = pd.concat(out); r.to_csv("data/real_prices_weekly.csv", index=False); print(len(r), "rows")
