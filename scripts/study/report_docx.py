"""Converts docs/final_report.html into an EDITABLE Word file (python-docx, stdlib HTML parser). Placeholders (class="ph") are highlighted yellow.
Usage: python scripts/study/report_docx.py <out.docx>"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "final_report.html"
out = Path(sys.argv[1])


class Conv(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.d = Document()
        st = self.d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
        self.par = None; self.tag_stack = []; self.skip = 0; self.ph = 0; self.bold = 0; self.ital = 0
        self.table = None; self.row = None; self.cell_txt = None; self.rows = []; self.in_cell = False
        self.list_kind = []; self.in_cap = False; self.pending_style = None

    def _p(self, style=None):
        self.par = self.d.add_paragraph(style=style) if not self.in_cell else None
        return self.par

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag in ("style", "script", "svg", "head"):
            self.skip += 1
        if self.skip:
            return
        cls = a.get("class", "")
        if tag in ("h1", "h2", "h3"):
            self.pending_style = {"h1": "Heading 1", "h2": "Heading 2", "h3": "Heading 3"}[tag]; self._p(self.pending_style)
        elif tag == "p" and not self.in_cell:
            self._p()
        elif tag == "li":
            self._p("List Bullet" if (self.list_kind[-1:] == ["ul"]) else "List Number")
        elif tag in ("ul", "ol"):
            self.list_kind.append(tag)
        elif tag == "figcaption":
            self._p(); self.in_cap = True
        elif tag == "table":
            self.rows = []
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.in_cell = True; self.cell_txt = ""
        elif tag in ("b", "strong"):
            self.bold += 1
        elif tag in ("i", "em"):
            self.ital += 1
        elif tag == "span" and "ph" in cls.split():
            self.ph += 1
        elif tag == "br" and self.par is not None and not self.in_cell:
            self.par.add_run().add_break()
        elif tag == "img" and not self.in_cell:
            src = a.get("src", "")
            f = ROOT / "docs" / src
            if f.exists() and f.suffix.lower() in (".png", ".jpg", ".jpeg"):
                try:
                    self.d.add_picture(str(f), width=Inches(5.8))
                except Exception:
                    pass
        elif tag == "section" and "cover" in cls:
            pass
        if "pb" in cls or (tag == "section" and ("chapter" in cls or "front" in cls or "toc" in cls)):
            if len(self.d.paragraphs) > 3:
                self.d.add_page_break()

    def handle_endtag(self, tag):
        if tag in ("style", "script", "svg", "head") and self.skip:
            self.skip -= 1; return
        if self.skip:
            return
        if tag in ("td", "th"):
            self.row.append(re.sub(r"\s+", " ", self.cell_txt).strip()); self.in_cell = False
        elif tag == "tr":
            if self.row:
                self.rows.append(self.row)
        elif tag == "table" and self.rows:
            n = max(len(r) for r in self.rows)
            t = self.d.add_table(rows=len(self.rows), cols=n); t.style = "Light Grid Accent 1"
            for i, r in enumerate(self.rows):
                for j in range(n):
                    t.cell(i, j).text = r[j] if j < len(r) else ""
            self.d.add_paragraph(); self.rows = []
        elif tag in ("ul", "ol") and self.list_kind:
            self.list_kind.pop()
        elif tag in ("b", "strong"):
            self.bold = max(0, self.bold - 1)
        elif tag in ("i", "em"):
            self.ital = max(0, self.ital - 1)
        elif tag == "span" and self.ph:
            self.ph -= 1
        elif tag == "figcaption":
            self.in_cap = False

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_cell:
            self.cell_txt += data; return
        txt = re.sub(r"\s+", " ", data)
        if not txt.strip() and (self.par is None or not self.par.text):
            return
        if self.par is None:
            self._p()
        r = self.par.add_run(txt)
        r.bold = bool(self.bold) or None; r.italic = bool(self.ital or self.in_cap) or None
        if self.ph:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


c = Conv()
c.feed(SRC.read_text(encoding="utf-8"))
c.d.save(str(out))
print("docx saved", out, "paragraphs:", len(c.d.paragraphs), "tables:", len(c.d.tables), "pictures:", len(c.d.inline_shapes))
