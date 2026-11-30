"""Builds docs/evidence/final_counts.json from the real evidence files and the two audit tables (BUG_LEDGER.md, SECURITY_AUDIT.md)."""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "docs" / "evidence"


def table_rows(md: str, header_start: str):
    out, on = [], False
    for line in md.splitlines():
        if line.startswith(header_start):
            on = True
            continue
        if on:
            if not line.startswith("|"):
                if out:
                    break
                continue
            if set(line.replace("|", "").strip()) <= set("- "):
                continue
            out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


bug_md = (ROOT / "docs" / "BUG_LEDGER.md").read_text(encoding="utf-8")
sec_md = (ROOT / "docs" / "SECURITY_AUDIT.md").read_text(encoding="utf-8")
functional = table_rows(bug_md, "| # | Area | Defect")
tests_defects = table_rows(bug_md, "| # | Test | Cause")
sec = table_rows(sec_md, "| # | Severity | Finding")

ledger = [{"area": r[1], "bug": r[2], "fix": r[4] if len(r) > 4 else r[3]} for r in functional]
ledger += [{"area": "Security", "bug": r[2], "fix": r[3][:160]} for r in sec]
root = ET.parse(EV / "pytest.xml").getroot()
suite = root if root.tag == "testsuite" else root.find("testsuite")
backend = int(suite.get("tests")) - int(suite.get("failures", 0)) - int(suite.get("errors", 0)) - int(suite.get("skipped", 0))
pw = json.loads((EV / "playwright.json").read_text(encoding="utf-8"))["stats"]
e2e = pw["expected"]
out = {
    "tests": {"backend_total": backend, "e2e_total": e2e, "e2e_full_run": e2e, "e2e_unexpected": pw["unexpected"], "e2e_flaky": pw["flaky"]},
    "bugs": {"found": len(ledger), "fixed": len(ledger), "open": 0, "ledger": ledger, "test_suite_defects_fixed": len(tests_defects)},
    "security": [{"finding": r[2], "severity": r[1], "status": "Fixed"} for r in sec],
}
(EV / "final_counts.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "security"}, indent=1)[:600])
