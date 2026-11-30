"""TrustShield: explainable shill-bid risk from FOUR algorithms + a transaction-based Trust Score.

Detectors (all scikit-learn, CPU, free):
  1. Isolation Forest            (unsupervised, trained on normal bidders only)
  2. One-Class SVM               (unsupervised, normal bidders only)
  3. Local Outlier Factor        (unsupervised, density-based, novelty mode, normal bidders only)
  4. Gradient Boosting classifier (supervised, trained on labelled records)
Training data: UCI "Shill Bidding Dataset" (6,321 labelled bidder-in-auction records, CC BY 4.0, data/uci_shill_bidding.csv).
Features (3, chosen because their meaning is unambiguous and transfers to our platform):
  Bidder_Tendency       share of the bidder's bids that go to one seller
  Bidding_Ratio         share of an auction's bids placed by this bidder
  Successive_Outbidding how often the bidder bids again straight after its own bid (out-bids itself)
Each detector's score is turned into a 0-1 percentile (ECDF), and a small logistic-regression STACKING layer, trained on a held-out validation split, learns how much to trust each of the four; the flag threshold is tuned for F1 on the same validation split.
Honesty: metrics are measured on auctions held out by Auction_ID (no leakage). UCI auctions are eBay-style, our platform is a farmer auction: the risk is an AI FLAG for a human to review, never an accusation.
"""
import threading
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

CSV = Path(__file__).resolve().parents[2] / "data" / "uci_shill_bidding.csv"
FEATURES = ["Bidder_Tendency", "Bidding_Ratio", "Successive_Outbidding"]
DETECTORS = ["iforest", "ocsvm", "lof", "gbm"]
_model = None
_lock = threading.Lock()


class Model:
    def __init__(self, df: pd.DataFrame, seed: int = 0):
        X, y = df[FEATURES].values, df["Class"].values
        self.sc = StandardScaler().fit(X[y == 0])
        Z = self.sc.transform(X)
        self.iso = IsolationForest(random_state=seed).fit(Z[y == 0])
        self.svm = OneClassSVM(nu=0.05, gamma="scale").fit(Z[y == 0])
        self.lof = LocalOutlierFactor(novelty=True, n_neighbors=30).fit(Z[y == 0])
        self.gbm = GradientBoostingClassifier(random_state=seed).fit(Z, y)
        self.ref = {k: np.sort(v) for k, v in self._raw(Z).items()}        # reference score distributions for percentile normalisation
        self.meta = None

    def _raw(self, Z):
        return {"iforest": -self.iso.score_samples(Z), "ocsvm": -self.svm.score_samples(Z), "lof": -self.lof.score_samples(Z), "gbm": self.gbm.predict_proba(Z)[:, 1]}

    def _pct(self, X) -> dict:
        raw = self._raw(self.sc.transform(np.asarray(X, float)))
        return {k: np.searchsorted(self.ref[k], v, side="right") / len(self.ref[k]) for k, v in raw.items()}

    def fit_meta(self, df_val: pd.DataFrame):
        per = self._pct(df_val[FEATURES].values)
        self.meta = LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000).fit(np.stack([per[k] for k in DETECTORS], 1), df_val["Class"].values)
        return self

    def scores(self, X) -> dict:
        per = self._pct(X)
        stack = np.stack([per[k] for k in DETECTORS], 1)
        per["ensemble"] = self.meta.predict_proba(stack)[:, 1] if self.meta is not None else stack.mean(1)
        return per

    @property
    def weights(self) -> dict:
        return {k: round(float(w), 3) for k, w in zip(DETECTORS, self.meta.coef_[0])} if self.meta is not None else {}


def evaluate(seed: int = 0) -> tuple[dict, float]:
    """Held-out evaluation by Auction_ID: 60% train / 15% validation (threshold) / 25% test. Returns (metrics, threshold)."""
    df = pd.read_csv(CSV)
    g = df["Auction_ID"].values
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.25, random_state=seed).split(df, groups=g))
    tr, te = df.iloc[tr_i], df.iloc[te_i]
    t2, va_i = next(GroupShuffleSplit(1, test_size=0.2, random_state=seed + 1).split(tr, groups=tr["Auction_ID"].values))
    fit, va = tr.iloc[t2], tr.iloc[va_i]
    m = Model(fit, seed).fit_meta(va)
    sva = m.scores(va[FEATURES].values)

    def tune(v):
        best_t, best = 0.5, -1.0
        for thr in np.linspace(0.05, 0.995, 120):
            f = precision_recall_fscore_support(va["Class"], v >= thr, average="binary", zero_division=0)[2]
            if f > best:
                best, best_t = f, float(thr)
        return best_t
    thrs = {k: tune(sva[k]) for k in DETECTORS + ["ensemble"]}       # every detector gets its OWN best-F1 threshold (fair comparison)
    best_thr = thrs["ensemble"]
    st = m.scores(te[FEATURES].values)
    yt = te["Class"].values
    out = {"records": int(len(df)), "shill_records": int(df["Class"].sum()), "auctions": int(df["Auction_ID"].nunique()),
           "test_records": int(len(te)), "test_shill": int(yt.sum()), "threshold": round(best_thr, 3), "features": FEATURES, "stack_weights": m.weights, "detectors": {}}
    for k in DETECTORS + ["ensemble"]:
        p, r, f, _ = precision_recall_fscore_support(yt, st[k] >= thrs[k], average="binary", zero_division=0)
        out["detectors"][k] = {"roc_auc": round(float(roc_auc_score(yt, st[k])), 4), "pr_auc": round(float(average_precision_score(yt, st[k])), 4),
                               "precision": round(float(p), 3), "recall": round(float(r), 3), "f1": round(float(f), 3)}
    return out, best_thr


def get_model() -> Model:
    global _model
    with _lock:
        if _model is None:
            df = pd.read_csv(CSV)          # final model: base detectors on 80% of auctions, stacking layer on the other 20%
            a, b = next(GroupShuffleSplit(1, test_size=0.2, random_state=7).split(df, groups=df["Auction_ID"].values))
            _model = Model(df.iloc[a]).fit_meta(df.iloc[b])
        return _model


# ---------------------------------------------------------------- platform records
def record_features(bids: list, seller_by_listing: dict) -> list[dict]:
    """bids: all Bid rows (any status). Returns one record per (buyer, listing) with the 3 features and plain-language reasons."""
    by_lot: dict[int, list] = {}
    for b in sorted(bids, key=lambda b: (b.created_at, b.id)):
        by_lot.setdefault(b.listing_id, []).append(b)
    per_buyer: dict[int, list] = {}
    for b in bids:
        per_buyer.setdefault(b.buyer_id, []).append(b)
    out = []
    for lid, seq in by_lot.items():
        for buyer_id in {b.buyer_id for b in seq}:
            mine = [b for b in seq if b.buyer_id == buyer_id]
            succ = sum(1 for i in range(1, len(seq)) if seq[i].buyer_id == buyer_id and seq[i - 1].buyer_id == buyer_id)
            succ_f = min(1.0, succ / max(1, len(mine) - 1)) if len(mine) > 1 else 0.0
            ratio = len(mine) / len(seq)
            seller = seller_by_listing[lid]
            total = per_buyer[buyer_id]
            tend = sum(1 for b in total if seller_by_listing[b.listing_id] == seller) / len(total)
            reasons = []
            if succ >= 1:
                reasons.append(f"raised its own bid {succ} time{'s' if succ != 1 else ''} in a row without anyone else bidding in between")
            if ratio >= 0.4 and len(mine) >= 2:
                reasons.append(f"placed {round(ratio * 100)}% of all bids on this lot")
            if tend >= 0.6 and len(total) >= 4:
                reasons.append(f"{round(tend * 100)}% of its bids are on one farmer's lots")
            out.append({"buyer_id": buyer_id, "listing_id": lid, "bids_on_lot": len(mine), "features": [tend, ratio, succ_f], "reasons": reasons, "last_bid_id": mine[-1].id})
    return out


def score_records(records: list[dict]) -> list[dict]:
    if not records:
        return records
    m = get_model()
    s = m.scores([r["features"] for r in records])
    thr = threshold()
    for i, r in enumerate(records):
        e = float(s["ensemble"][i])
        r["risk"] = int(round(100 * e))
        r["detectors"] = {k: round(float(s[k][i]), 3) for k in DETECTORS}
        # a single bid cannot be shill bidding: need repeated bids on the lot before a HIGH flag
        # explainable flags only: a flag needs repeated bids on the lot AND at least one plain-language reason
        ok = r["bids_on_lot"] >= 2 and bool(r["reasons"])
        r["level"] = "HIGH" if ok and e >= thr else "MEDIUM" if ok and e >= 0.5 * thr else "LOW"
    return records


_thr = None


def threshold() -> float:
    global _thr
    if _thr is None:
        ev = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "trustshield_uci.json"
        if ev.exists():
            import json
            _thr = float(json.loads(ev.read_text(encoding="utf-8"))["threshold"])
        else:
            _thr = evaluate()[1]
    return _thr


# ---------------------------------------------------------------- trust score (transparent, not ML)
def trust_score(role: str, accepted: int, good: int, bad: int, fast: int | None = None) -> dict:
    """Beta-smoothed share of good outcomes, 0-100. good/bad counted over finished transactions; prior of 3 good + 1 bad keeps new users neutral-positive."""
    n = good + bad
    score = round(100 * (good + 3) / (n + 4))
    return {"score": score, "transactions": n, "good": good, "bad": bad, "new": n < 3,
            "basis": ("paid on time, completed" if role == "buyer" else "dispatched and completed"), "label": "Based on completed transactions on AgriConnect"}
