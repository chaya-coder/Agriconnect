"""Free-only guard: fails if a payment SDK, paid-API client or API-key requirement appears anywhere in the dependencies or source."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANNED = ["stripe", "razorpay", "paypal", "braintree", "paytm", "phonepe", "cashfree", "instamojo", "payu", "billdesk", "twilio", "msg91", "openai", "anthropic",
          "google-generativeai", "cohere", "sendgrid", "mailgun", "firebase", "aws-sdk", "boto3", "mapbox", "googlemaps"]


def _deps():
    names = []
    for line in (ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"[A-Za-z0-9_.\-]+", line.strip())
        if m:
            names.append(m.group(0).lower())
    pkg = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
    names += [n.lower() for n in {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}]
    return names


def test_no_paid_or_payment_dependencies():
    bad = [n for n in _deps() for b in BANNED if b in n]
    assert not bad, f"paid/payment dependency found: {bad}"


def test_no_paid_endpoints_in_source():
    pat = re.compile(r"api\.(stripe|razorpay|openai|anthropic|twilio|paypal)\.|checkout\.razorpay|js\.stripe\.com|maps\.googleapis", re.I)
    hits = []
    for base, exts in [(ROOT / "backend" / "app", {".py"}), (ROOT / "frontend" / "src", {".ts", ".tsx"})]:
        for f in base.rglob("*"):
            if f.suffix in exts and pat.search(f.read_text(encoding="utf-8", errors="ignore")):
                hits.append(str(f.relative_to(ROOT)))
    assert not hits, f"paid-service URL in source: {hits}"


def test_env_example_needs_no_api_keys():
    env = (ROOT / ".env.example")
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            assert not re.match(r"\s*[A-Z_]*(API_KEY|SECRET_KEY_LIVE|STRIPE|RAZORPAY)[A-Z_]*\s*=\s*\S+", line), f"key required: {line}"
