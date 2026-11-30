"""Merge hand-corrected strings (frontend/src/locales/_overrides.json) over the machine translations.
Only keys that exist in _source.json are applied; placeholder sets must match or the override is skipped and reported."""
import json
import re
from pathlib import Path

LOC = Path(__file__).resolve().parent.parent / "frontend" / "src" / "locales"
PH = re.compile(r"\{[a-zA-Z_]+\}")


def main():
    src = set(json.loads((LOC / "_source.json").read_text(encoding="utf-8")))
    ov = json.loads((LOC / "_overrides.json").read_text(encoding="utf-8"))
    for lang, table in ov.items():
        if lang.startswith("_"):
            continue
        path = LOC / f"{lang}.json"
        cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() and path.stat().st_size > 2 else {}
        applied = skipped = 0
        for k, v in table.items():
            if k not in src or sorted(PH.findall(k)) != sorted(PH.findall(v)):
                print(f"  skip {lang}: {k!r}"); skipped += 1; continue
            cur[k] = v; applied += 1
        path.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{lang}: applied {applied}, skipped {skipped}, total {len(cur)}")


if __name__ == "__main__":
    main()
