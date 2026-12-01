"""Merges every scene clip with its narration, burns captions + a chapter chip, and concatenates the final MP4.
Usage: python assemble.py <out.mp4>"""
import json, re, subprocess, sys
from pathlib import Path

from scenes import SCENES

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
SEG = OUT / "seg"
SEG.mkdir(exist_ok=True)
D = json.loads((OUT / "durations.json").read_text(encoding="utf-8"))
CAP = json.loads((OUT / "captions.json").read_text(encoding="utf-8"))

CHIPS = {
    "a05_login": "Farmer: sign in and dashboard", "a06_listing": "Farmer: list a crop", "a07_bidding": "Winning feature 1 · FairDeal",
    "a08_waitwise": "Winning feature 2 · WaitWise + PriceNet", "a09_trust": "Winning feature 3 · TrustShield", "a10_pool": "Winning feature 4 · KrishiPool",
    "a11_agent": "Winning feature 5 · KrishiSathi + 22 languages", "a12_trade": "Winning feature 6 · Integrity engine: accept, pay, complete",
    "a13_tour": "Also built: wallet, store, market, reports, admin", "a14_mobile": "Works on a 360 px phone",
}
FONT = "C\\:/Windows/Fonts/segoeuib.ttf"
LEAD = 0.45      # narration starts slightly after the picture
TAIL = 0.9


def srt_time(t):
    h, rem = divmod(t, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def make_srt(sid, d):
    sents = [x.strip() for x in re.split(r"(?<=[.?!])\s+", CAP[sid]) if x.strip()]
    chunks = []
    for s in sents:                       # split very long sentences so a caption never exceeds ~2 lines
        if len(s) <= 120:
            chunks.append(s); continue
        parts = re.split(r"(?<=,)\s+", s); cur = ""
        for p in parts:
            if len(cur) + len(p) > 115 and cur:
                chunks.append(cur.strip()); cur = p
            else:
                cur += " " + p
        if cur.strip():
            chunks.append(cur.strip())
    total = sum(len(c) for c in chunks)
    t, lines = LEAD, []
    for i, c in enumerate(chunks, 1):
        dur = d * len(c) / total
        lines.append(f"{i}\n{srt_time(t)} --> {srt_time(t + dur - 0.05)}\n{c}\n")
        t += dur
    f = SEG / f"{sid}.srt"
    f.write_text("\n".join(lines), encoding="utf-8")
    return f.name


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-1500:]); raise SystemExit(f"ffmpeg failed: {' '.join(cmd[:6])}")


segs = []
for sc in SCENES:
    sid = sc["id"]; d = D[sid]; L = round(d + LEAD + TAIL, 2)
    clip = OUT / "clips" / f"{sid}.webm"
    if not clip.exists():
        raise SystemExit(f"missing clip {clip}")
    srt = make_srt(sid, d)
    chip = CHIPS.get(sid)
    vf = []
    if sid == "a14_mobile":      # phone-sized recording centred on a branded backdrop
        vf = ["[0:v]fps=30,scale=-2:680,setsar=1[ph]", "color=c=0x123824:s=1280x720:r=30[bg]", "[bg][ph]overlay=(W-w)/2:20:shortest=1[v0]"]
    else:
        vf = ["[0:v]fps=30,scale=1280:720,setsar=1[v0]"]
    chain = "[v0]tpad=stop_mode=clone:stop_duration=3,trim=duration=%s,setpts=PTS-STARTPTS" % L
    if chip:
        chain += f",drawtext=fontfile='{FONT}':text='{chip.replace(chr(58), chr(92) + chr(58))}':x=28:y=22:fontsize=26:fontcolor=white:box=1:boxcolor=0x1E5B3CDD:boxborderw=14"
    if sc["kind"] == "app":
        pass
    chain += f",subtitles={srt}:force_style='FontName=Segoe UI,FontSize=19,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&HA0000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=22'"
    chain += f",fade=t=in:d=0.35,fade=t=out:st={L - 0.4}:d=0.4[vout]"
    fc = ";".join(vf + [chain])
    af = f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},apad=whole_dur={L},atrim=duration={L},afade=t=in:d=0.15,afade=t=out:st={L - 0.4}:d=0.4[aout]"
    outf = SEG / f"{sid}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-i", str(OUT / "audio" / f"{sid}.mp3"), "-filter_complex", fc + ";" + af,
           "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", str(outf)]
    run(cmd, cwd=SEG)           # cwd = seg folder so the subtitles filter can use a bare filename
    print("segment", sid, L)
    segs.append(outf)

lst = SEG / "list.txt"
lst.write_text("\n".join(f"file '{s.name}'" for s in segs), encoding="utf-8")
out = Path(sys.argv[1])
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "-movflags", "+faststart", str(out)], cwd=SEG)
print("final:", out, out.stat().st_size // 1024, "KB")
