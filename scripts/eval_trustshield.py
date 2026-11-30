"""Evaluates TrustShield on the UCI Shill Bidding dataset (held-out auctions) and writes docs/evidence/trustshield_uci.json. Several seeds are averaged to show stability."""
import json, sys
from pathlib import Path
sys.path.insert(0, "backend")
from app import trustshield
runs = [trustshield.evaluate(seed) for seed in range(5)]
first = runs[0][0]
mean = {k: {m: round(sum(r[0]["detectors"][k][m] for r in runs) / len(runs), 3) for m in first["detectors"][k]} for k in first["detectors"]}
first["detectors_mean_5_splits"] = mean
first["threshold"] = round(sum(r[1] for r in runs) / len(runs), 3)
first["source"] = "UCI Shill Bidding Dataset (CC BY 4.0), auctions held out by Auction_ID; 5 random splits averaged"
Path("docs/evidence/trustshield_uci.json").write_text(json.dumps(first, indent=1), encoding="utf-8")
for k, v in mean.items(): print(k, v)
print("threshold", first["threshold"])
