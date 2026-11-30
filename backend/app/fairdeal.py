"""FairDeal: estimate what the farmer actually keeps from each bid.

estimated net = price * bid_qty(quintals) - transport - handling - other
Pure functions; the agent only explains these numbers, never computes them.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import radians, sin, cos, asin, sqrt

Q = Decimal("0.01")
KG_PER_Q = Decimal(100)


def haversine_km(lat1, lon1, lat2, lon2) -> Decimal:
    """Straight-line distance (an estimate; real road distance is longer)."""
    if None in (lat1, lon1, lat2, lon2):
        return Decimal(0)
    lat1, lon1, lat2, lon2 = map(lambda v: radians(float(v)), (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return Decimal(6371 * 2 * asin(sqrt(a))).quantize(Q, ROUND_HALF_UP)


@dataclass
class Assumptions:
    transport_rate_per_qtl_km: Decimal = Decimal("1.50")  # Rs per quintal per km (editable what-if)
    handling_per_qtl: Decimal = Decimal("10.00")           # loading / weighing
    other_costs: Decimal = Decimal("0")                    # farmer-declared, total


@dataclass
class BidInput:
    bid_id: int
    buyer: str
    price: Decimal            # Rs per quintal
    quantity_kg: Decimal
    term: str                 # PICKUP | DELIVER
    distance_km: Decimal = Decimal(0)


def evaluate(bid: BidInput, lot_kg: Decimal, a: Assumptions) -> dict:
    qtl = (bid.quantity_kg / KG_PER_Q)
    gross = bid.price * qtl
    transport = Decimal(0) if bid.term == "PICKUP" else bid.distance_km * a.transport_rate_per_qtl_km * qtl
    handling = a.handling_per_qtl * qtl
    other = a.other_costs if bid.quantity_kg > 0 else Decimal(0)
    net = gross - transport - handling - other
    return {
        "bid_id": bid.bid_id, "buyer": bid.buyer, "term": bid.term,
        "price": bid.price.quantize(Q), "quantity_kg": bid.quantity_kg,
        "gross": gross.quantize(Q, ROUND_HALF_UP),
        "transport": transport.quantize(Q, ROUND_HALF_UP),
        "handling": handling.quantize(Q, ROUND_HALF_UP),
        "other": other.quantize(Q, ROUND_HALF_UP),
        "net_total": net.quantize(Q, ROUND_HALF_UP),
        "net_per_qtl": (net / qtl).quantize(Q, ROUND_HALF_UP) if qtl else Decimal(0),
        "unsold_kg": max(lot_kg - bid.quantity_kg, Decimal(0)),
        "distance_km": bid.distance_km,
    }


def rank(bids: list[BidInput], lot_kg: Decimal, a: Assumptions | None = None) -> dict:
    a = a or Assumptions()
    rows = [evaluate(b, lot_kg, a) for b in bids]
    by_price = sorted(rows, key=lambda r: (-r["price"], r["bid_id"]))
    for i, r in enumerate(by_price, 1):
        r["price_rank"] = i
    by_net = sorted(rows, key=lambda r: (-r["net_per_qtl"], r["bid_id"]))
    for i, r in enumerate(by_net, 1):
        r["net_rank"] = i
        r["reversal"] = r["net_rank"] != r["price_rank"]
    top_price = by_price[0] if by_price else None
    top_net = by_net[0] if by_net else None
    insight = None
    if top_price and top_net and top_price["bid_id"] != top_net["bid_id"]:
        diff = (top_net["net_per_qtl"] - top_price["net_per_qtl"]).quantize(Q)
        insight = {
            "reversal": True, "highest_price_bid": top_price["bid_id"], "best_net_bid": top_net["bid_id"],
            "net_per_qtl_gain": diff,
            "text": (f"{top_net['buyer']}'s lower price (₹{top_net['price']:,.0f}/qtl) leaves an estimated "
                     f"₹{diff:,.0f}/qtl MORE than {top_price['buyer']}'s highest price (₹{top_price['price']:,.0f}/qtl)."),
        }
    return {
        "rows": by_net, "insight": insight,
        "assumptions": {
            "transport_rate_per_qtl_km": a.transport_rate_per_qtl_km, "handling_per_qtl": a.handling_per_qtl,
            "other_costs": a.other_costs,
            "distance_basis": "Straight-line (haversine) estimate from OpenStreetMap coordinates; road distance is longer.",
            "disclaimer": "Estimate only, not guaranteed income. Farmer edits are what-if and not saved.",
        },
    }
