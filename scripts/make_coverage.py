"""Write frontend/src/locales/_coverage.json {code: fraction translated} so the UI can say honestly how complete a language is."""
import json
from pathlib import Path

LOC = Path(__file__).resolve().parent.parent / "frontend" / "src" / "locales"
src = set(json.loads((LOC / "_source.json").read_text(encoding="utf-8")))
cov = {}
for p in sorted(LOC.glob("*.json")):
    if p.name.startswith("_"):
        continue
    d = json.loads(p.read_text(encoding="utf-8"))
    cov[p.stem] = round(len(src & set(d)) / len(src), 3)
(LOC / "_coverage.json").write_text(json.dumps(cov, indent=1), encoding="utf-8")
print({k: v for k, v in cov.items()})
