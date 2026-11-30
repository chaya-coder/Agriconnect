"""Machine-translate the UI strings into the scheduled languages with AI4Bharat IndicTrans2 (open model, runs locally, no API key).
Usage:  python translate_indictrans2.py [lang_code ...]     (default: all)
- Placeholders like {n} and protected terms (brand names, units) are swapped for neutral tokens before translation and
  restored afterwards. Any output whose placeholders do not match the source is REJECTED (left untranslated) and listed.
- Output is resumable: frontend/src/locales/<code>.json is written after each batch.
- Every file produced here is MACHINE-TRANSLATED and UNREVIEWED; the app labels it so.
Model: ai4bharat/indictrans2-en-indic-dist-200M (MIT).  Toolkit: IndicTransToolkit."""
import json
import re
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from IndicTransToolkit.processor import IndicProcessor

ROOT = Path(__file__).resolve().parent.parent
LOC = ROOT / "frontend" / "src" / "locales"
MODEL = "ai4bharat/indictrans2-en-indic-dist-200M"
CODES = {"as": "asm_Beng", "bn": "ben_Beng", "brx": "brx_Deva", "doi": "doi_Deva", "gu": "guj_Gujr", "hi": "hin_Deva", "kn": "kan_Knda",
         "ks": "kas_Arab", "kok": "gom_Deva", "mai": "mai_Deva", "ml": "mal_Mlym", "mni": "mni_Mtei", "mr": "mar_Deva", "ne": "npi_Deva",
         "or": "ory_Orya", "pa": "pan_Guru", "sa": "san_Deva", "sat": "sat_Olck", "sd": "snd_Arab", "ta": "tam_Taml", "te": "tel_Telu", "ur": "urd_Arab"}
PROTECT = ["KrishiSathi", "AgriConnect", "FairDeal", "OTP", "WebSocket", "kg", "qtl"]
PH = re.compile(r"\{[a-zA-Z_]+\}")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def shield(s: str):
    """Swap placeholders / protected terms for ASCII tokens the model tends to copy through."""
    saved = []
    def rep(m):
        saved.append(m.group(0)); return f"X{len(saved) - 1}Y"
    pat = "|".join([PH.pattern] + [re.escape(p) for p in PROTECT] + [r"₹\s?\d[\d,]*"])
    return re.sub(pat, rep, s), saved


def unshield(s: str, saved: list[str]):
    for i, v in enumerate(saved):
        s = re.sub(rf"X\s?{i}\s?Y", lambda _m, v=v: v, s)
    return s


def main():
    langs = sys.argv[1:] or list(CODES)
    src = json.loads((LOC / "_source.json").read_text(encoding="utf-8"))
    print("loading model on", DEVICE, flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float32).to(DEVICE).eval()
    ip = IndicProcessor(inference=True)
    report = {}
    for code in langs:
        path = LOC / f"{code}.json"
        done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        todo = [s for s in src if s not in done]
        t0 = time.time(); rejected = []
        for i in range(0, len(todo), 16):
            batch = todo[i:i + 16]
            shielded = [shield(s) for s in batch]
            pre = ip.preprocess_batch([s for s, _ in shielded], src_lang="eng_Latn", tgt_lang=CODES[code])
            enc = tok(pre, truncation=True, padding="longest", return_tensors="pt", max_length=256).to(DEVICE)
            with torch.inference_mode():
                out = model.generate(**enc, num_beams=3, num_return_sequences=1, max_length=256, use_cache=False)
            dec = tok.batch_decode(out, skip_special_tokens=True, clean_up_tokenization_spaces=True)
            post = ip.postprocess_batch(dec, lang=CODES[code])
            for s, (_, saved), tr in zip(batch, shielded, post):
                tr = unshield(tr, saved)
                if sorted(PH.findall(tr)) != sorted(PH.findall(s)) or not tr.strip():
                    rejected.append(s)  # placeholder damaged -> keep English fallback rather than ship a broken string
                else:
                    done[s] = tr
            path.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{code}: {len(done)}/{len(src)}  ({time.time() - t0:.0f}s)", flush=True)
        report[code] = {"translated": len(done), "rejected": rejected}
        (LOC / "_report.json").write_text(json.dumps(report | json.loads((LOC / "_report.json").read_text(encoding="utf-8")) if (LOC / "_report.json").exists() else report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("finished", flush=True)


if __name__ == "__main__":
    main()
