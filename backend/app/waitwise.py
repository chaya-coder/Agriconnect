"""WaitWise: 'accept now or wait?' for a farmer's best bid.
Compares accepting today's best FairDeal net with holding the produce and selling d days later:
   expected_net(d) = net_now x price_ratio(d) x (1 - spoilage(d)) - storage x d
price_ratio comes from PriceNet (weekly P50, linearly interpolated), spoilage from a labelled per-crop daily rate raised on rainy days
(Open-Meteo precipitation probability, free, no key), and the chance that waiting beats today comes from the PriceNet band.
Estimate only: the spoilage / storage figures are editable assumptions, not measured values for the produce."""
import math

import httpx

# assumed daily loss rate when stored (fraction of value). Labelled assumptions; post-harvest loss studies report roughly 1-12% per cycle for perishables.
SPOIL_PER_DAY = {"tomato": 0.015, "onion": 0.003, "rice": 0.0002, "wheat": 0.0002, "cotton": 0.0002, "sugarcane": 0.010}
STORAGE_PER_QTL_DAY = {"tomato": 4.0, "onion": 1.5, "rice": 0.6, "wheat": 0.6, "cotton": 0.8, "sugarcane": 0.0}
WAIT_DAYS = [3, 7, 14, 21, 28]


def rain_probabilities(lat, lon, days=7):
    """Daily precipitation probability (0..1) for the next days from Open-Meteo; [] if unavailable (never blocks the advice)."""
    try:
        r = httpx.get("https://api.open-meteo.com/v1/forecast", params={"latitude": float(lat), "longitude": float(lon), "daily": "precipitation_probability_max", "forecast_days": days, "timezone": "auto"}, timeout=3.0)
        r.raise_for_status()
        return [(v or 0) / 100 for v in r.json()["daily"]["precipitation_probability_max"]]
    except Exception:
        return []


def _interp(pts, d):
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if d <= d1:
            return r0 + (r1 - r0) * (d - d0) / (d1 - d0)
    return pts[-1][1]


def _ratio(weeks, last, d):
    return _interp([(0, 1.0)] + [(7 * w["h"], w["p50"] / last) for w in weeks], d)


def _sigma(weeks, last, d):
    return _interp([(0, 0.0)] + [(7 * w["h"], (w["p90"] - w["p10"]) / 2.56 / last) for w in weeks], d)


def _cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def advise(net_now: float, crop: str, forecast: dict | None, urgency: float = 0.3, rain: list[float] | None = None, momentum: int = 0) -> dict:
    """net_now: best bid's FairDeal net per quintal today. forecast: PriceNet result dict (or None)."""
    c = crop.lower()
    s = SPOIL_PER_DAY.get(c, 0.005)
    stor = STORAGE_PER_QTL_DAY.get(c, 1.0)
    urgency = min(max(urgency, 0.0), 1.0)
    base = {"net_now": round(net_now, 2), "assumptions": {"spoilage_per_day_pct": round(s * 100, 2), "storage_per_qtl_day": stor, "urgency": urgency,
            "note": "Spoilage and storage are labelled assumptions for the crop, not measurements of your produce."}, "label": "Estimate - not guaranteed"}
    if not forecast or not forecast.get("supported") or not forecast.get("weeks"):
        return {**base, "action": "ACCEPT", "options": [], "supported": False,
                "reason": "No reliable price forecast for this crop and market, so WaitWise cannot show a case for waiting. Judge the bid on its FairDeal net."}
    last, weeks = forecast["last_price"], forecast["weeks"]
    rain = rain or []
    options = []
    for d in WAIT_DAYS:
        ratio = _ratio(weeks, last, d)
        window = rain[:min(d, len(rain))]
        spoil_rate = s * (1 + 0.5 * sum(window) / len(window)) if window else s    # rainy days raise perishable loss
        spoil = 1 - (1 - spoil_rate) ** d
        exp = net_now * ratio * (1 - spoil) - stor * d
        sd = net_now * _sigma(weeks, last, d)
        p_beat = 1 - _cdf((net_now - exp) / sd) if sd > 0 else (1.0 if exp > net_now else 0.0)
        options.append({"days": d, "expected_net": round(exp, 2), "low": round(exp - 1.28 * sd, 2), "high": round(exp + 1.28 * sd, 2), "gain_pct": round(100 * (exp / net_now - 1), 1),
                        "spoilage_pct": round(100 * spoil, 1), "chance_beats_now": round(p_beat, 2)})
    best = max(options, key=lambda o: o["expected_net"])
    need = 3 + 12 * urgency                                    # % gain needed before waiting is worth the risk; higher when the farmer needs cash
    mom = " Bids on this lot are arriving fast, which is a reason not to hold back." if momentum >= 3 else ""
    if best["gain_pct"] < need:
        action, reason = "ACCEPT", f"Waiting is not expected to pay: the best case is {best['gain_pct']:+.1f}% after spoilage and storage (you need at least {need:.0f}% for your urgency)." + mom
    elif best["chance_beats_now"] < 0.65:
        action, reason = "SPLIT", f"Waiting {best['days']} days could add {best['gain_pct']:+.1f}% but is only about {int(best['chance_beats_now'] * 100)}% likely: sell about 60% now and keep 40% for later." + mom
    else:
        action, reason = "WAIT", f"Waiting {best['days']} days is expected to add {best['gain_pct']:+.1f}% ({int(best['chance_beats_now'] * 100)}% chance it beats today)." + mom
    return {**base, "supported": True, "action": action, "best_wait": best, "options": options, "reason": reason,
            "rain_days_next_7": round(sum(rain[:7]), 1) if rain else None, "rain_source": "Open-Meteo (free forecast)" if rain else "Weather unavailable: rain risk not included",
            "price_source": forecast.get("shown"), "forecast_beats_baseline": forecast.get("beats_baseline")}
