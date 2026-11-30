"""Report -> PDF with real page numbers in the contents page (two passes). Usage: python scripts/study/report_pdf.py <out.pdf>"""
import re, subprocess, sys
from pathlib import Path
from pypdf import PdfReader
ROOT = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]); html = ROOT / "docs" / "final_report.html"
src = html.read_text(encoding="utf-8")
def render(text):
    tmp = ROOT / "docs" / "_report_tmp.html"; tmp.write_text(text, encoding="utf-8")
    subprocess.run(["node", str(ROOT / "scripts/study/html_to_pdf.mjs"), str(tmp), str(out), "AgriConnect AI — Project Report"], cwd=ROOT / "frontend", check=True)
    tmp.unlink()
render(src)
texts = [re.sub(r"\s+", " ", p.extract_text() or "") for p in PdfReader(str(out)).pages]
pat = re.compile(r'<a href="#([^"]+)"><span>(.*?)</span><span class="dots"></span><span></span></a>')
def fill(m):
    title = re.sub(r"<[^>]+>", "", m.group(2)).replace("&amp;", "&").strip()
    for i in range(3, len(texts)):
        if title in texts[i]:
            return f'<a href="#{m.group(1)}"><span>{m.group(2)}</span><span class="dots"></span><span>{i+1}</span></a>'
    return m.group(0)
new = pat.sub(fill, src)
render(new)
print("pages", len(PdfReader(str(out)).pages), "numbered", len(re.findall(r'<span>\d+</span></a>', new)))
