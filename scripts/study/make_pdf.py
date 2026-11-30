"""Two-pass PDF build: render, find the page of every heading, re-render with real page numbers in the contents page.
Usage: .venv/Scripts/python scripts/study/make_pdf.py <out.pdf>"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_study_guide as g  # noqa: E402
from pypdf import PdfReader  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1])
html = ROOT / "docs" / "study_guide.html"


def render(pages):
    doc, toc = g.render(pages)
    html.write_text(doc, encoding="utf-8")
    subprocess.run(["node", str(ROOT / "scripts" / "study" / "html_to_pdf.mjs"), str(html), str(out), "AgriConnect AI — Study Guide"], cwd=ROOT / "frontend", check=True)
    return toc


toc = render(None)
reader = PdfReader(str(out))
texts = [re.sub(r"\s+", " ", (pg.extract_text() or "")) for pg in reader.pages]
pages = {}
for lv, hid, title in toc:
    key = re.sub(r"\s+", " ", title).strip()
    start = 2   # skip cover and contents pages
    for i in range(start, len(texts)):
        if key in texts[i]:
            pages[hid] = i + 1
            break
toc = render(pages)
print("pages:", len(PdfReader(str(out)).pages), "| headings located:", len(pages), "/", len(toc))
