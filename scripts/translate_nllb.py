"""Machine-translate the UI strings with Meta's open NLLB-200 (distilled 600M) model, run locally — free, no API key.
Usage:  python translate_nllb.py [lang_code ...]      (default: every language NLLB supports)

Coverage: NLLB-200 supports 19 of the 22 scheduled languages. Bodo (brx), Dogri (doi) and Konkani (kok) are NOT supported, so they
get no machine translation here and fall back to English in the UI (listed as gaps in LANGUAGES.md).
Placeholders such as {n} and protected terms (brand names, units, ₹ amounts) are swapped for neutral tokens before translation and
restored afterwards. Output whose placeholders do not match the source is REJECTED (English fallback) and listed in _report.json.
Resumable: frontend/src/locales/<code>.json is written after every batch. ALL output is machine-translated and UNREVIEWED.
Model: facebook/nllb-200-distilled-600M (CC-BY-NC 4.0, Meta AI / NLLB Team)."""
import json
import re
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
LOC = ROOT / "frontend" / "src" / "locales"
MODEL = "facebook/nllb-200-distilled-600M"
CODES = {"as": "asm_Beng", "bn": "ben_Beng", "gu": "guj_Gujr", "hi": "hin_Deva", "kn": "kan_Knda", "ks": "kas_Arab", "mai": "mai_Deva",
         "ml": "mal_Mlym", "mni": "mni_Beng", "mr": "mar_Deva", "ne": "npi_Deva", "or": "ory_Orya", "pa": "pan_Guru", "sa": "san_Deva",
         "sat": "sat_Olck", "sd": "snd_Arab", "ta": "tam_Taml", "te": "tel_Telu", "ur": "urd_Arab"}
UNSUPPORTED = ["brx", "doi", "kok"]
PROTECT = ["KrishiSathi", "AgriConnect", "FairDeal", "WaitWise", "PriceNet", "TrustShield", "KrishiPool", "OTP", "kg", "qtl"]
PH = re.compile(r"\{[a-zA-Z_]+\}")


def shield(s: str):
    saved = []
    def rep(m):
        saved.append(m.group(0)); return f"X{len(saved) - 1}Y"
    pat = "|".join([PH.pattern] + [rf"\b{re.escape(p)}\b" for p in PROTECT] + [r"₹\s?\d[\d,]*"])
    return re.sub(pat, rep, s), saved


def unshield(s: str, saved: list[str]):
    for i, v in enumerate(saved):
        s = re.sub(rf"X\s?{i}\s?Y", lambda _m, v=v: v, s)
    return s


def main():
    langs = sys.argv[1:] or list(CODES)
    src = json.loads((LOC / "_source.json").read_text(encoding="utf-8"))
    print("loading", MODEL, flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, src_lang="eng_Latn")
    torch.set_num_threads(4)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL).eval()
    rp = LOC / "_report.json"
    report = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
    for code in langs:
        if code not in CODES:
            print(f"{code}: not supported by NLLB-200 -> English fallback", flush=True); continue
        path = LOC / f"{code}.json"
        done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        todo = sorted((s for s in src if s not in done), key=len)   # similar lengths per batch = less padding = faster
        rejected, t0 = [], time.time()
        for i in range(0, len(todo), 24):
            batch = todo[i:i + 24]
            sh = [shield(s) for s in batch]
            enc = tok([s for s, _ in sh], return_tensors="pt", padding=True, truncation=True, max_length=256)
            with torch.inference_mode():
                out = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(CODES[code]), num_beams=1, do_sample=False, max_new_tokens=200)
            for s, (_, saved), tr in zip(batch, sh, tok.batch_decode(out, skip_special_tokens=True)):
                tr = unshield(tr.strip(), saved)
                if not tr or sorted(PH.findall(tr)) != sorted(PH.findall(s)):
                    rejected.append(s)
                else:
                    done[s] = tr
            path.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{code}: {len(done)}/{len(src)} ({time.time() - t0:.0f}s)", flush=True)
        report[code] = {"translated": len(done), "total": len(src), "rejected": rejected}
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("finished", flush=True)


if __name__ == "__main__":
    main()
