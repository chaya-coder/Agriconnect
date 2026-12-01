"""Generates the animated HTML graphic scenes (1280x720). Each element appears on a timeline stretched to that scene's narration length."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "graphics"
OUT.mkdir(exist_ok=True)
D = json.loads((ROOT / "out" / "durations.json").read_text(encoding="utf-8"))
QR = (ROOT.parent / "docs" / "deck" / "qr.png").as_posix()

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1280px;height:720px;overflow:hidden;background:#F9F5EA;font-family:'Segoe UI',Arial,sans-serif;color:#1F2A24}
:root{--forest:#1E5B3C;--deep:#123824;--amber:#D29922;--terra:#A23B2A;--leaf:#E4EEE2;--ink2:#4A5A50;--line:#D9D2BC}
.bg{position:absolute;inset:0;background:radial-gradient(900px 500px at 85% -10%,#E8F0DC 0%,transparent 60%),radial-gradient(700px 400px at -5% 110%,#F3E6C4 0%,transparent 60%)}
.bar{position:absolute;left:0;top:0;bottom:0;width:14px;background:var(--forest)}
h1{font-family:Georgia,'Times New Roman',serif;font-weight:700;color:var(--deep);font-size:46px;letter-spacing:-.5px}
.top{position:absolute;left:64px;top:38px;right:64px}
.sub{color:var(--ink2);font-size:20px;margin-top:8px}
.foot{position:absolute;left:64px;bottom:22px;font-size:14px;color:#6A776F}
.ap{opacity:0;transform:translateY(22px) scale(.98);animation:ap .7s cubic-bezier(.2,.8,.2,1) forwards;animation-delay:var(--t,0s)}
@keyframes ap{to{opacity:1;transform:none}}
.fade{opacity:0;animation:fd .9s ease forwards;animation-delay:var(--t,0s)}
@keyframes fd{to{opacity:1}}
.card{background:#fff;border:1.5px solid var(--line);border-radius:22px;padding:22px 24px;box-shadow:0 10px 30px rgba(18,56,36,.07)}
.pill{display:inline-block;padding:9px 18px;border-radius:999px;background:var(--leaf);color:var(--forest);font-weight:700;font-size:18px}
.amber{background:#F6E7C1;color:#7A5410}
.glyph{width:54px;height:54px;border-radius:16px;background:var(--leaf);display:grid;place-items:center;font-size:28px}
.t{font-family:Georgia,serif;font-size:25px;font-weight:700;color:var(--deep)}
.d{font-size:17px;color:var(--ink2);margin-top:6px;line-height:1.35}
.grid{position:absolute;left:64px;right:64px;display:grid;gap:20px}
.glow{animation:gl 2.4s ease-in-out infinite}
@keyframes gl{50%{box-shadow:0 0 0 6px rgba(210,153,34,.25),0 10px 30px rgba(18,56,36,.1)}}
"""


def page(title, body, extra_css="", extra_js=""):
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{CSS}{extra_css}</style></head><body><div class='bg'></div><div class='bar'></div>{body}<script>{extra_js}</script></body></html>"


def stag(n, d, start=0.8, end=0.82):
    """n delays spread over the narration."""
    span = d * end - start
    return [round(start + span * i / max(n, 1), 2) for i in range(n)]


def write(name, html):
    (OUT / f"{name}.html").write_text(html, encoding="utf-8")


# ---------------------------------------------------------------- s01 title
d = D["s01_title"]
write("s01_title", page("title", f"""
<style>
.c1{{position:absolute;width:520px;height:520px;border-radius:50%;background:#DDEBD3;right:-120px;top:-160px;animation:fl 9s ease-in-out infinite}}
.c2{{position:absolute;width:360px;height:360px;border-radius:50%;background:#F2DFAE;left:-110px;bottom:-130px;animation:fl 11s ease-in-out infinite reverse}}
@keyframes fl{{50%{{transform:translate(30px,24px) scale(1.06)}}}}
.logo{{position:absolute;left:120px;top:150px;width:120px;height:120px;border-radius:32px;background:var(--forest);display:grid;place-items:center;animation:pop 1s cubic-bezier(.2,1.4,.3,1) both}}
@keyframes pop{{from{{transform:scale(.2) rotate(-25deg);opacity:0}}}}
.big{{position:absolute;left:120px;top:290px;font-family:Georgia,serif;font-size:104px;font-weight:700;color:var(--deep);letter-spacing:-2px}}
.big span{{color:var(--amber)}}
.tag{{position:absolute;left:124px;top:430px;width:900px;font-size:30px;color:var(--ink2);line-height:1.35}}
.pills{{position:absolute;left:124px;top:545px;display:flex;gap:14px}}
</style>
<div class='c1'></div><div class='c2'></div>
<div class='logo'><svg width='70' height='70' viewBox='0 0 24 24' fill='none' stroke='#F9F5EA' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M12 21v-8'/><path d='M12 13c0-4 3-6 7-6 0 4-3 6-7 6z'/><path d='M12 15c0-3-2-5-6-5 0 3 2 5 6 5z'/></svg></div>
<div class='big ap' style='--t:.6s'>Agri<span>Connect</span> AI</div>
<div class='tag ap' style='--t:1.6s'>Farmers trade directly and fairly &mdash; live bidding, honest numbers, in their own language.</div>
<div class='pills'><span class='pill ap' style='--t:{d*0.35:.1f}s'>Live bidding</span><span class='pill ap' style='--t:{d*0.42:.1f}s'>FairDeal net income</span><span class='pill ap' style='--t:{d*0.5:.1f}s'>22 languages + voice</span><span class='pill amber ap' style='--t:{d*0.6:.1f}s'>Free &middot; no payment gateway</span></div>
<div class='foot'>End-to-end demo &middot; github.com/chaya-coder/Agriconnect</div>"""))

# ---------------------------------------------------------------- s02 problem
d = D["s02_problem"]
t = stag(3, d, 2.0, 0.5)
cards = [("₹", "Middlemen take a cut", "Farm-gate prices stay far below what buyers pay."), ("◔", "Prices are hard to see", "No single place shows live demand and fair prices."), ("文", "Apps speak English", "Most farmers read and speak their own language.")]
body = "<div class='top'><h1 class='ap'>Farmers sell far below what buyers pay</h1><div class='sub ap' style='--t:.4s'>Source: the project problem statement &mdash; no invented statistics.</div></div><div class='grid' style='top:170px;grid-template-columns:repeat(3,1fr)'>"
for (g, h, s), tt in zip(cards, t):
    body += f"<div class='card ap' style='--t:{tt}s;min-height:190px'><div class='glyph' style='background:#F7E3DD;color:var(--terra)'>{g}</div><div class='t' style='margin-top:14px'>{h}</div><div class='d'>{s}</div></div>"
body += "</div>"
body += f"<div class='ap' style='--t:{d*0.58:.1f}s;position:absolute;left:64px;right:64px;top:420px;text-align:center;font-size:44px;color:var(--forest)'>&#8595;</div>"
body += f"<div class='card glow ap' style='--t:{d*0.62:.1f}s;position:absolute;left:64px;right:64px;top:490px;background:var(--deep);border-color:var(--deep);color:#fff;text-align:center;padding:30px'><div style='font-family:Georgia,serif;font-size:40px;font-weight:700'>AgriConnect AI</div><div style='font-size:24px;margin-top:8px;color:#CFE3CF'>Direct &middot; Transparent &middot; In your language</div></div>"
write("s02_problem", page("problem", body))

# ---------------------------------------------------------------- s03 roles + flow
d = D["s03_roles"]
t = stag(4, d, 1.8, 0.28)
roles = [("🌾", "Farmer", "Lists produce, sees live bids, accepts the best deal."), ("🏪", "Buyer", "Verified by admin; bids live; pays from a prepaid wallet."), ("🏭", "Company", "Sells seeds and equipment; sponsors offers."), ("🛡", "Admin", "Verifies users, moderates, keeps the audit log.")]
body = "<div class='top'><h1 class='ap'>One platform, four roles</h1></div><div class='grid' style='top:120px;grid-template-columns:repeat(4,1fr)'>"
for (g, h, s), tt in zip(roles, t):
    body += f"<div class='card ap' style='--t:{tt}s;min-height:200px'><div class='glyph'>{g}</div><div class='t' style='margin-top:12px'>{h}</div><div class='d'>{s}</div></div>"
body += "</div>"
steps = ["1  List", "2  Bid", "3  Choose", "4  Pay", "5  Deliver"]
st = stag(5, d, d * 0.38, 0.42)
body += f"<div class='ap' style='--t:{d*0.36:.1f}s;position:absolute;left:64px;top:380px;font-family:Georgia,serif;font-size:30px;font-weight:700;color:var(--deep)'>How a trade works</div>"
body += "<div style='position:absolute;left:64px;right:64px;top:440px;display:flex;gap:12px'>"
for s_, tt in zip(steps, st):
    body += f"<div class='ap' style='--t:{tt}s;flex:1;background:var(--forest);color:#fff;border-radius:18px;padding:22px 10px;text-align:center;font-size:26px;font-weight:700;clip-path:polygon(0 0,92% 0,100% 50%,92% 100%,0 100%,8% 50%)'>{s_}</div>"
body += "</div>"
body += f"<div class='card ap' style='--t:{d*0.82:.1f}s;position:absolute;left:64px;right:64px;top:575px;background:var(--leaf);padding:18px 26px;font-size:22px;color:var(--deep)'><b>Every step is one database transaction</b> &mdash; row locks, unique indexes, append-only ledgers. Nobody can win the same lot twice.</div>"
write("s03_roles", page("roles", body))

# ---------------------------------------------------------------- s04 winning features
d = D["s04_winning"]
feats = [("1", "FairDeal", "Which bid leaves me the most money?", "Net per quintal after transport & handling"),
         ("2", "WaitWise + PriceNet", "Accept now, or wait?", "Own forecast ensemble + spoilage + rain risk"),
         ("3", "TrustShield", "Is this bid real?", "4 detectors, one explainable risk score"),
         ("4", "KrishiPool", "I only have 600 kg…", "Pool nearby farmers into one truckload"),
         ("5", "KrishiSathi", "Explain it in my language", "Voice agent; numbers never invented"),
         ("6", "Integrity engine", "Can money vanish?", "Row locks, ledgers, signed callbacks")]
tt = [round(2.0 + i * (d * 0.12), 1) for i in range(6)]
body = "<div class='top'><h1 class='ap'>The six winning features</h1><div class='sub ap' style='--t:.4s'>Each one answers a question a farmer or buyer really has.</div></div><div class='grid' style='top:160px;grid-template-columns:repeat(3,1fr)'>"
for (n, h, q, s), x in zip(feats, tt):
    body += f"<div class='card ap' style='--t:{x}s;min-height:230px'><div style='display:flex;align-items:center;gap:12px'><div class='glyph' style='background:var(--forest);color:#fff;font-weight:800;font-family:Georgia,serif'>{n}</div><div class='t'>{h}</div></div><div style='margin-top:14px;font-size:21px;font-style:italic;color:var(--forest)'>&ldquo;{q}&rdquo;</div><div class='d' style='margin-top:10px'>{s}</div></div>"
body += "</div>"
write("s04_winning", page("winning", body))

# ---------------------------------------------------------------- s15 architecture
d = D["s15_arch"]
layers = [("Web client", "Next.js 16 · Tailwind · Chart.js · 22-language UI · accessible (WCAG 2 AA)", "#E4EEE2", "#1E5B3C"),
          ("API", "FastAPI · JWT · role + owner checks · WebSocket live bids · security headers", "#E8EEF7", "#2A5C8F"),
          ("Database", "PostgreSQL · NUMERIC money · row locks · unique indexes · append-only ledgers", "#F6E7C1", "#7A5410"),
          ("Free local AI services (optional)", "NLLB-200 translation · MMS-TTS Kannada voice · Chronos-Bolt forecast · Ollama LLM (optional)", "#EFE9FB", "#5B3FA0"),
          ("Free data & tools", "Agmarknet history · Open-Meteo rain · OpenStreetMap · UCI shill-bidding data", "#F7E3DD", "#A23B2A")]
tt = stag(5, d, 1.5, 0.7)
body = "<div class='top'><h1 class='ap'>Architecture in five layers</h1><div class='sub ap' style='--t:.4s'>A modular monolith: simple to run, easy to test, free to operate.</div></div>"
for i, ((h, s, bgc, col), x) in enumerate(zip(layers, tt)):
    top = 150 + i * 108
    body += f"<div class='ap' style='--t:{x}s;position:absolute;left:{110 + i*10}px;right:{110 + i*10}px;top:{top}px;height:92px;border-radius:22px;background:{bgc};border:2px solid {col};display:flex;align-items:center;padding:0 28px;gap:24px'><div style='font-family:Georgia,serif;font-size:27px;font-weight:700;color:{col};width:290px'>{h}</div><div style='font-size:19px;color:#2C3A32;line-height:1.3'>{s}</div></div>"
body += f"<div class='fade' style='--t:{d*0.86:.1f}s;position:absolute;left:64px;right:64px;bottom:30px;text-align:center'><span class='pill amber' style='font-size:22px'>No paid API &middot; no payment gateway &middot; LLM optional</span></div>"
write("s15_arch", page("arch", body))

# ---------------------------------------------------------------- s16 deployment
d = D["s16_deploy"]
a, b2, c, e = d * 0.12, d * 0.3, d * 0.48, d * 0.7
body = f"""
<div class='top'><h1 class='ap'>How it is deployed</h1><div class='sub ap' style='--t:.4s'>Website in the cloud &middot; backend and AI on our own machine &middot; joined by a tunnel</div></div>
<svg width='1280' height='720' style='position:absolute;left:0;top:0'>
 <defs><marker id='ar' markerWidth='10' markerHeight='10' refX='8' refY='5' orient='auto'><path d='M0,0 L10,5 L0,10 z' fill='#1E5B3C'/></marker></defs>
 <g class='fade' style='--t:{a:.1f}s'>
  <rect x='40' y='200' width='190' height='120' rx='20' fill='#fff' stroke='#D9D2BC' stroke-width='2'/>
  <text x='135' y='248' text-anchor='middle' font-size='34'>🧑‍⚖️</text><text x='135' y='282' text-anchor='middle' font-size='20' font-weight='700' fill='#123824'>Judge's browser</text><text x='135' y='306' text-anchor='middle' font-size='15' fill='#4A5A50'>any device</text>
 </g>
 <g class='fade' style='--t:{b2:.1f}s'>
  <rect x='300' y='170' width='230' height='180' rx='20' fill='#111' stroke='#111'/>
  <text x='415' y='225' text-anchor='middle' font-size='40' fill='#fff'>▲</text><text x='415' y='262' text-anchor='middle' font-size='24' font-weight='700' fill='#fff'>Vercel (cloud)</text><text x='415' y='290' text-anchor='middle' font-size='15' fill='#ccc'>Next.js website</text><text x='415' y='312' text-anchor='middle' font-size='13' fill='#9c9'>agriconnect-ai-demo.vercel.app</text>
 </g>
 <g class='fade' style='--t:{c:.1f}s'>
  <rect x='600' y='190' width='190' height='140' rx='20' fill='#FDEBD3' stroke='#E08A1E' stroke-width='2'/>
  <text x='695' y='238' text-anchor='middle' font-size='34'>☁</text><text x='695' y='272' text-anchor='middle' font-size='21' font-weight='700' fill='#8A4B00'>Cloudflare</text><text x='695' y='298' text-anchor='middle' font-size='16' fill='#8A4B00'>encrypted tunnel</text>
 </g>
 <g class='fade' style='--t:{e:.1f}s'>
  <rect x='860' y='140' width='380' height='330' rx='26' fill='#E4EEE2' stroke='#1E5B3C' stroke-width='2.5'/>
  <text x='1050' y='176' text-anchor='middle' font-size='22' font-weight='700' fill='#123824'>Our own PC (free)</text>
  <rect x='885' y='195' width='330' height='52' rx='12' fill='#fff' stroke='#1E5B3C'/><text x='1050' y='228' text-anchor='middle' font-size='19' fill='#123824'>FastAPI backend · :8000</text>
  <rect x='885' y='258' width='330' height='52' rx='12' fill='#fff' stroke='#1E5B3C'/><text x='1050' y='291' text-anchor='middle' font-size='19' fill='#123824'>PostgreSQL database · :5433</text>
  <rect x='885' y='321' width='330' height='52' rx='12' fill='#fff' stroke='#5B3FA0'/><text x='1050' y='354' text-anchor='middle' font-size='19' fill='#5B3FA0'>Chronos forecast · :8002</text>
  <rect x='885' y='384' width='330' height='52' rx='12' fill='#fff' stroke='#5B3FA0'/><text x='1050' y='417' text-anchor='middle' font-size='19' fill='#5B3FA0'>Kannada voice · :8001</text>
 </g>
 <g stroke='#1E5B3C' stroke-width='4' fill='none' marker-end='url(#ar)'>
  <path class='fade' style='--t:{b2:.1f}s' d='M232 260 L296 260'/><path class='fade' style='--t:{c:.1f}s' d='M532 260 L596 260'/><path class='fade' style='--t:{e:.1f}s' d='M792 260 L856 260'/>
 </g>
 <g class='fade' style='--t:{e + 2:.1f}s'>
  <circle r='8' fill='#D29922'><animateMotion dur='1.6s' repeatCount='indefinite' path='M236 252 L292 252'/></circle>
  <circle r='8' fill='#D29922'><animateMotion dur='1.6s' repeatCount='indefinite' path='M536 252 L592 252'/></circle>
  <circle r='8' fill='#D29922'><animateMotion dur='1.6s' repeatCount='indefinite' path='M796 252 L852 252'/></circle>
  <circle r='8' fill='#A23B2A'><animateMotion dur='1.6s' begin='0.8s' repeatCount='indefinite' path='M852 280 L796 280'/></circle>
  <circle r='8' fill='#A23B2A'><animateMotion dur='1.6s' begin='0.8s' repeatCount='indefinite' path='M592 280 L536 280'/></circle>
  <circle r='8' fill='#A23B2A'><animateMotion dur='1.6s' begin='0.8s' repeatCount='indefinite' path='M292 280 L236 280'/></circle>
 </g>
 <g class='fade' style='--t:{d*0.18:.1f}s'>
  <rect x='300' y='400' width='230' height='84' rx='16' fill='#fff' stroke='#D9D2BC' stroke-width='2'/>
  <text x='415' y='432' text-anchor='middle' font-size='18' font-weight='700' fill='#123824'>GitHub (private copy)</text><text x='415' y='458' text-anchor='middle' font-size='14' fill='#4A5A50'>Vercel builds from here</text>
  <path d='M415 398 L415 354' stroke='#111' stroke-width='3' marker-end='url(#ar)' fill='none'/>
 </g>
</svg>
<div class='ap' style='--t:{d*0.6:.1f}s;position:absolute;left:64px;top:520px;width:560px'><div class='card' style='background:#FFF6E1;border-color:#E3C374'><div style='font-weight:800;color:#7A5410;font-size:20px'>Honest trade-off</div><div style='font-size:18px;margin-top:6px;line-height:1.4'>The public demo works <b>only while our machine is on</b>, and the tunnel address changes when it restarts.</div></div></div>
<div class='ap' style='--t:{d*0.75:.1f}s;position:absolute;left:660px;top:520px;width:560px'><div class='card' style='background:var(--leaf)'><div style='font-weight:800;color:var(--forest);font-size:20px'>Next step</div><div style='font-size:18px;margin-top:6px;line-height:1.4'>A free always-on server for the API and database; heavy AI models stay optional.</div></div></div>
"""
write("s16_deploy", page("deploy", body))

# ---------------------------------------------------------------- s17 tests
d = D["s17_tests"]
items = [("167", "backend tests", "Real PostgreSQL · rules first", 167), ("66", "browser tests", "Desktop + 360 px phone · all passing", 66), ("400", "simultaneous bids", "0 server errors · book stays correct", 400),
         ("16", "security findings fixed", "Independent red-team · each has a test", 16), ("32", "product bugs fixed", "0 open", 32), ("WCAG", "2 AA accessibility", "axe scans on every role", 0)]
tt = [round(1.6 + i * (d * 0.1), 1) for i in range(6)]
body = "<div class='top'><h1 class='ap'>Tested like a product</h1><div class='sub ap' style='--t:.4s'>Numbers from the latest runs &mdash; see docs/evidence in the repository.</div></div><div class='grid' style='top:160px;grid-template-columns:repeat(3,1fr)'>"
for (n, h, s, v), x in zip(items, tt):
    num = f"<span class='cnt' data-to='{v}' data-t='{x}'>0</span>" if v else n
    body += f"<div class='card ap' style='--t:{x}s;min-height:190px;text-align:center'><div style='font-family:Georgia,serif;font-size:76px;font-weight:700;color:var(--forest);line-height:1'>{num}</div><div class='t' style='font-size:23px;margin-top:6px'>{h}</div><div class='d'>{s}</div></div>"
body += "</div>"
body += f"<div class='fade' style='--t:{d*0.72:.1f}s;position:absolute;left:64px;right:64px;top:600px;text-align:center'><span class='pill'>Accessibility scans</span> <span class='pill'>360 px phones</span> <span class='pill'>Security red-team</span> <span class='pill amber'>Load + concurrency</span> <span class='pill'>Real PostgreSQL</span></div>"
js = "document.querySelectorAll('.cnt').forEach(e=>{const to=+e.dataset.to,t0=+e.dataset.t*1000;setTimeout(()=>{const s=performance.now();(function f(n){const p=Math.min(1,(n-s)/1400);e.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)})(s)},t0)})"
write("s17_tests", page("tests", body, extra_js=js))

# ---------------------------------------------------------------- s18 closing
d = D["s18_close"]
body = f"""
<div class='top'><h1 class='ap'>Honest about limits &middot; clear about what's next</h1></div>
<div class='card ap' style='--t:1.5s;position:absolute;left:64px;top:140px;width:560px;height:250px'><div class='t' style='color:var(--terra)'>Simulated today</div>
 <div class='d' style='font-size:21px;line-height:1.7;margin-top:10px'>&bull; SMS one-time code (shown, labelled)<br>&bull; Payments (sandbox, no real money)<br>&bull; Live market feed (demo seed + real history)<br>&bull; Translations (machine, unreviewed)</div></div>
<div class='card ap' style='--t:{d*0.3:.1f}s;position:absolute;left:656px;top:140px;width:560px;height:250px'><div class='t' style='color:var(--forest)'>Next</div>
 <div class='d' style='font-size:21px;line-height:1.7;margin-top:10px'>&bull; Real SMS + escrow, KYC<br>&bull; Native-reviewed translations<br>&bull; Always-on free hosting<br>&bull; DemandBoard, PassportQR, Mandi Pulse</div></div>
<div class='card ap' style='--t:{d*0.55:.1f}s;position:absolute;left:64px;right:64px;top:430px;height:230px;background:var(--deep);border-color:var(--deep);color:#fff;display:flex;align-items:center;gap:36px'>
 <img src='file:///{QR}' width='170' height='170' style='border-radius:14px;background:#fff;padding:8px'>
 <div><div style='font-family:Georgia,serif;font-size:46px;font-weight:700'>AgriConnect AI</div><div style='font-size:24px;color:#CFE3CF;margin-top:6px'>Farmers trade directly, fairly, in their own language.</div>
 <div style='margin-top:14px;font-size:21px;color:#F6E7C1'>Code: github.com/chaya-coder/Agriconnect<br>Live demo: agriconnect-ai-demo.vercel.app</div></div></div>
"""
write("s18_close", page("close", body))
print("graphics written:", sorted(p.name for p in OUT.glob("*.html")))
