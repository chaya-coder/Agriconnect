"""Extract every translatable English string (keys of the locale files).
Sources: t("...") / t('...') calls in frontend/src and the agent answer templates in backend/app/agent.py.
Writes frontend/src/locales/_source.json (sorted list). Placeholders look like {name} and must survive translation."""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FE = ROOT / "frontend" / "src"
T_CALL = re.compile(r"""\bt\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|`([^`$]*)`)""")
# strings passed to t() dynamically (crop names, statuses, categories...) are listed here explicitly
DYNAMIC = ["Rice", "Wheat", "Tomato", "Onion", "Cotton", "Sugarcane", "Maize", "Potato", "Groundnut", "Chilli", "Banana", "Ragi",
           "Retailer", "Wholesaler", "Company", "Consumer", "Placed", "Packed", "Shipped", "Delivered", "Equipment", "Seeds", "Fertilizers", "Tools", "All",
           "Fresh, uniform, no damage", "Good, minor marks", "Mixed or older stock", "once", "per sale", "pending until delivery confirmed",
           "Complete your profile", "List produce", "Respond to a bid (accept or reject)", "Buyer confirms produce 'as described'", "Completed sale",
           "Market modal price", "Highest", "Modal price (₹/qtl)", "vs 4 weeks", "vs 1 year", "Arrivals (qtl)", "Market",
           "Users", "Listings", "Bids", "Transactions", "Audit log", "User", "Role", "Status", "Actions", "Listing", "Highest bid", "Bid", "Buyer", "Price",
           "Parties", "Amount", "Transaction", "When", "Actor", "Action", "Target", "Reason", "Template answer (numbers from backend tools)",
           "Live", "Historical", "Forecast", "Demo seed", "AI explanation", "Simulated", "Sandbox", "Estimate", "Proxy", "Unreviewed",
           "Draft", "Ended", "Sold", "Unsold", "Cancelled", "Active", "Raised", "Rejected", "Accepted", "Voided", "Awaiting payment", "Paid", "Dispatched",
           "Completed", "Expired", "Refunded"]


def py_strings():
    src = (ROOT / "backend" / "app" / "agent.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "T" and isinstance(node.value, ast.Dict):
            out += [v.value for v in node.value.values if isinstance(v, ast.Constant)]
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "FAQ" and isinstance(node.value, ast.List):
            for el in node.value.elts:
                out.append(el.elts[1].value)
    return out


def main():
    found = set(DYNAMIC) | set(py_strings())
    for p in list(FE.rglob("*.tsx")) + list(FE.rglob("*.ts")):
        for m in T_CALL.finditer(p.read_text(encoding="utf-8")):
            s = next(g for g in m.groups() if g is not None)
            found.add(s.replace('\\"', '"').replace("\\'", "'"))
    keys = sorted(found)
    (FE / "locales" / "_source.json").write_text(json.dumps(keys, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(keys), "strings;", sum(len(k) for k in keys), "characters")


if __name__ == "__main__":
    main()
