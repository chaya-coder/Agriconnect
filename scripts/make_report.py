"""Build docs/TEST_REPORT.html — a self-contained evidence report with charts (inline SVG, no external assets).
Inputs (all produced by real runs; missing inputs are reported as 'Not executed', never invented):
  docs/evidence/pytest.xml          pytest --junitxml
  docs/evidence/playwright.json     playwright test --reporter=json
  docs/evidence/locale-coverage.json  (copied from frontend/e2e-report by the E7 test)
  docs/evidence/a11y.json           (axe results per page)
  docs/evidence/loadtest.json       (load run summary)
  forecast metrics are computed live from the database (same code the dashboard uses)."""
import html
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "docs" / "evidence"
GREEN, AMBER, RED, BLUE, GREY = "#1d5a3a", "#d9992b", "#a83a2b", "#2f5d8a", "#b9b3a2"


def load(name):
    p = EV / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def esc(s):
    return html.escape(str(s))


def bar_chart(title, rows, width=720, unit="", colors=None, note="", names=None):
    """rows: [(label, value) or (label, [v1, v2])]. Horizontal bars."""
    if not rows:
        return f"<section><h3>{esc(title)}</h3><p class='na'>Not executed</p></section>"
    multi = isinstance(rows[0][1], (list, tuple))
    series = len(rows[0][1]) if multi else 1
    mx = max((max(v) if multi else v) for _, v in rows) or 1
    colors = colors or [GREEN, AMBER, BLUE, RED]
    h = 34 * len(rows) + 20
    out = [f"<svg viewBox='0 0 {width} {h}' role='img' aria-label='{esc(title)}' class='chart'>"]
    for i, (label, v) in enumerate(rows):
        vals = list(v) if multi else [v]
        y = 10 + i * 34
        short = label if len(label) <= 34 else label[:33] + '…'
        out.append(f"<text x='0' y='{y + 14}' class='lbl'>{esc(short)}</text>")
        for k, val in enumerate(vals):
            w = int((width - 330) * (val / mx))
            by = y + k * (22 // series) if series > 1 else y
            bh = 22 // series if series > 1 else 20
            out.append(f"<rect x='250' y='{by}' width='{max(w, 1)}' height='{bh}' rx='3' fill='{colors[k % len(colors)]}'/>")
            out.append(f"<text x='{254 + w}' y='{by + bh - 3}' class='val'>{val:g}{unit}</text>")
    out.append("</svg>")
    legend = ""
    if multi:
        names = names or [f"series {i + 1}" for i in range(series)]
        legend = "<p class='legend'>" + " ".join(f"<span><i style='background:{colors[k % len(colors)]}'></i>{esc(n)}</span>" for k, n in enumerate(names)) + "</p>"
    return f"<section><h3>{esc(title)}</h3>{legend}{''.join(out)}<p class='note'>{esc(note)}</p></section>"


def stacked_status(title, counts):
    total = sum(counts.values()) or 1
    segs, x = [], 0
    for k, c in [("passed", GREEN), ("failed", RED), ("skipped", GREY)]:
        n = counts.get(k, 0)
        w = 700 * n / total
        if n:
            segs.append(f"<rect x='{x:.0f}' y='0' width='{w:.0f}' height='26' fill='{c}'/><text x='{x + 6:.0f}' y='18' fill='#fff' class='val' style='fill:#fff'>{k} {n}</text>")
        x += w
    return f"<div class='row'><b>{esc(title)}</b> <span class='n'>{total} total</span><svg viewBox='0 0 700 26' class='chart' role='img' aria-label='{esc(title)}'>{''.join(segs)}</svg></div>"


def pytest_counts():
    p = EV / "pytest.xml"
    if not p.exists():
        return None
    r = ET.parse(p).getroot()
    ts = r if r.tag == "testsuite" else r.find("testsuite")
    t, f, e, s = (int(ts.get(k, 0)) for k in ("tests", "failures", "errors", "skipped"))
    return {"passed": t - f - e - s, "failed": f + e, "skipped": s}


def pw_counts():
    d = load("playwright.json")
    if not d:
        return None, []
    c = {"passed": 0, "failed": 0, "skipped": 0}
    rows = []

    def walk(suite):
        for sp in suite.get("specs", []):
            st = "passed" if sp["ok"] else "failed"
            if all(t["status"] == "skipped" for t in sp["tests"]):
                st = "skipped"
            c[st] += 1
            dur = sum(r["duration"] for t in sp["tests"] for r in t["results"]) / 1000
            rows.append((sp["title"][:62], round(dur, 1)))
        for s in suite.get("suites", []):
            walk(s)
    for s in d["suites"]:
        walk(s)
    return c, rows


def forecast_rows():
    try:
        sys.path.insert(0, str(ROOT / "backend"))
        from sqlalchemy import select
        from app.db import SessionLocal
        from app.forecast import forecast_series
        from app.models import MarketPrice
        out = []
        with SessionLocal() as db:
            for crop in ["Tomato", "Onion", "Rice", "Wheat", "Cotton", "Sugarcane"]:
                rows = db.execute(select(MarketPrice).where(MarketPrice.crop == crop, MarketPrice.market == "Bengaluru").order_by(MarketPrice.date)).scalars().all()
                if len(rows) < 40:
                    continue
                f = forecast_series([float(r.modal_price) for r in rows], [r.date.isocalendar().week for r in rows])
                if f["supported"]:
                    m = f["metrics"]
                    out.append((f"{crop} ({'model wins' if f['beats_baseline'] else 'baseline wins'})", [m["model_mae"], m["naive_mae"]]))
        return out
    except Exception as e:  # database not available -> say so
        print("forecast metrics skipped:", e)
        return []


def main():
    parts = []
    py = pytest_counts()
    pw, pw_rows = pw_counts()
    parts.append("<section><h2>1. Test results</h2>")
    parts.append(stacked_status("Backend (pytest)", py) if py else "<p class='na'>Backend tests: Not executed</p>")
    parts.append(stacked_status("End-to-end (Playwright, real frontend + backend + PostgreSQL)", pw) if pw else "<p class='na'>E2E: Not executed</p>")
    if pw_rows:
        parts.append(bar_chart("E2E scenario duration (seconds)", pw_rows, unit="s"))
    parts.append("</section>")

    parts.append("<section><h2>2. Forecast accuracy (time-ordered validation)</h2>")
    parts.append(bar_chart("Model vs naive baseline, mean absolute error (lower is better)", forecast_rows(), names=["Ridge model MAE (₹)", "Naive baseline MAE (₹)"], note="Bengaluru market, demo seed data. The dashboard shows the baseline whenever the model does not beat it."))
    parts.append("</section>")

    cov = load("locale-coverage.json")
    parts.append("<section><h2>3. Language coverage</h2>")
    if cov:
        parts.append(bar_chart(f"Translated UI strings per language (of {len(json.loads((ROOT / 'frontend/src/locales/_source.json').read_text(encoding='utf-8')))})", [(k, v["translated"]) for k, v in cov.items()], colors=[BLUE],
                               note="Machine-translated (NLLB-200) and unreviewed; Bodo, Dogri, Konkani have no free model and show an English fallback banner."))
    else:
        parts.append("<p class='na'>Not executed</p>")
    parts.append("</section>")

    a11y = load("a11y.json")
    parts.append("<section><h2>4. Accessibility (axe-core, WCAG 2 A/AA)</h2>")
    if a11y:
        tally = {}
        for page, vs in a11y.items():
            for v in vs:
                imp = v.split(":")[0]
                tally[imp] = tally.get(imp, 0) + 1
        parts.append(bar_chart(f"Findings across {len(a11y)} page scans by impact", [(k, tally.get(k, 0)) for k in ("critical", "serious", "moderate", "minor")], colors=[RED]))
        parts.append(f"<p class='note'>{sum(1 for v in a11y.values() if not v)} of {len(a11y)} page scans had no findings at all.</p>")
    else:
        parts.append("<p class='na'>Not executed</p>")
    parts.append("</section>")

    lt = load("loadtest.json")
    parts.append("<section><h2>5. Load test</h2>")
    if lt:
        parts.append(bar_chart("Requests per second by endpoint", [(k, v["rps"]) for k, v in lt["results"].items()], colors=[GREEN]))
        parts.append(bar_chart("Latency p99 (ms)", [(k, v["p99_ms"]) for k, v in lt["results"].items()], colors=[AMBER]))
        parts.append(f"<p class='note'>{esc(lt.get('note', ''))}</p>")
    else:
        parts.append("<p class='na'>Not executed</p>")
    parts.append("</section>")

    doc = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AgriConnect AI — Test evidence report</title>
<style>
body{{font:16px/1.55 system-ui,Segoe UI,Arial,sans-serif;color:#1b2a22;background:#fbf8f1;margin:0;padding:32px;max-width:900px;margin-inline:auto}}
h1{{font-family:Georgia,serif;color:#123524;margin:0 0 4px}} h2{{font-family:Georgia,serif;color:#123524;border-bottom:2px solid #e4ddcb;padding-bottom:4px;margin-top:36px}}
h3{{margin:18px 0 4px;font-size:16px}} .chart{{width:100%;height:auto;display:block}} .lbl{{font-size:12px;fill:#1b2a22}} .val{{font-size:11px;fill:#3f4f46}}
.na{{color:#8f2d20;font-weight:600}} .note{{color:#55655b;font-size:13px}} .legend span{{margin-right:14px;font-size:13px}} .legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:middle}}
.row{{margin:10px 0}} .n{{color:#55655b;font-size:13px}} section{{break-inside:avoid}}
</style><body>
<h1>AgriConnect AI — test evidence report</h1>
<p class="note">Generated {datetime.now().strftime('%d %b %Y %H:%M')} from real test runs. Sections marked “Not executed” have no evidence yet — nothing is estimated or invented.</p>
{''.join(parts)}
</body></html>"""
    out = ROOT / "docs" / "TEST_REPORT.html"
    out.write_text(doc, encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
