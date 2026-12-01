// Records the real running app (localhost:3000 + API :8000) for each 'a..' scene, timed to the narration length.
// Run from frontend/:   node ../video/record_app.mjs [sceneId ...]
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const { chromium, request } = createRequire(path.resolve("package.json"))("@playwright/test");

const ROOT = path.resolve("../video");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "out/durations.json"), "utf8"));
const only = process.argv.slice(2);
const API = "http://localhost:8000/api";
const WEB = "http://localhost:3000";
const W = 1280, H = 720;
const clips = path.join(ROOT, "out/clips");
fs.mkdirSync(clips, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ api helpers
const ctxApi = await request.newContext();
const call = async (token, p, body, method) => {
  const r = await ctxApi.fetch(API + p, { method: method ?? (body !== undefined ? "POST" : "GET"), data: body, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), "X-AgriConnect-Dev": "1" } });
  return { status: r.status(), json: await r.json().catch(() => null) };
};
const login = async (email) => (await call("", "/auth/login", { email, password: "Demo@1234" })).json.token;

// ------------------------------------------------------------------ cursor overlay + pacing helpers
const CURSOR = () => {
  const add = () => {
    if (document.getElementById("__cur")) return;
    const c = document.createElement("div"); c.id = "__cur";
    c.style.cssText = "position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transition:transform .04s linear;transform:translate(-100px,-100px)";
    c.innerHTML = "<svg width='26' height='26' viewBox='0 0 24 24'><path d='M3 2l7 18 2.6-7.4L20 10z' fill='#111' stroke='#fff' stroke-width='1.6' stroke-linejoin='round'/></svg>";
    document.documentElement.appendChild(c);
    addEventListener("mousemove", (e) => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true);
    addEventListener("mousedown", (e) => {
      const r = document.createElement("div");
      r.style.cssText = `position:fixed;left:${e.clientX - 20}px;top:${e.clientY - 20}px;width:40px;height:40px;border-radius:50%;border:3px solid #D29922;z-index:2147483646;pointer-events:none;animation:__rp .6s ease-out forwards`;
      document.documentElement.appendChild(r); setTimeout(() => r.remove(), 700);
    }, true);
    const st = document.createElement("style"); st.textContent = "@keyframes __rp{from{transform:scale(.3);opacity:1}to{transform:scale(1.6);opacity:0}}"; document.head.appendChild(st);
  };
  if (document.readyState !== "loading") add(); else addEventListener("DOMContentLoaded", add);
};

class Scene {
  constructor(page, T) { this.page = page; this.T = T; this.t0 = Date.now(); this.x = 640; this.y = 360; }
  el() { return (Date.now() - this.t0) / 1000; }
  async until(frac) { const ms = frac * this.T * 1000 - (Date.now() - this.t0); if (ms > 0) await sleep(ms); }
  async move(x, y, steps = 28) { await this.page.mouse.move(x, y, { steps }); this.x = x; this.y = y; }
  async to(loc, steps = 28) { const b = await loc.boundingBox(); if (!b) return false; await this.move(b.x + b.width / 2, b.y + Math.min(b.height / 2, 30), steps); return true; }
  async click(loc, steps = 28) { try { await loc.scrollIntoViewIfNeeded({ timeout: 4000 }); await this.to(loc, steps); await sleep(250); await loc.click({ timeout: 6000 }); } catch (e) { console.log("  click failed:", String(e).split("\n")[0]); } }
  async type(loc, text, delay = 110) { try { await this.to(loc, 22); await loc.click({ timeout: 6000 }); await loc.pressSequentially(text, { delay }); } catch (e) { console.log("  type failed:", String(e).split("\n")[0]); } }
  async scroll(dy, ms) { await this.page.evaluate(([d, m]) => new Promise((res) => { const s = performance.now(), y0 = scrollY; (function f(n) { const p = Math.min(1, (n - s) / m); scrollTo(0, y0 + d * (p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2)); p < 1 ? requestAnimationFrame(f) : res(); })(s); }), [dy, ms]); }
  async scrollTop(ms = 800) { await this.scroll(-(await this.page.evaluate(() => scrollY)), ms); }
  async nav(url, wait = 1200) { await this.page.goto(WEB + url, { waitUntil: "domcontentloaded" }); try { await this.page.waitForLoadState("networkidle", { timeout: 15000 }); } catch {} await sleep(wait); }
  async asUser(token, lang = "en") { if (this.page.url() === "about:blank") await this.page.goto(WEB + "/favicon.ico"); await this.page.evaluate(([t, l]) => { localStorage.setItem("ac_token", t); localStorage.setItem("ac_lang", l); }, [token, lang]); }
}

// ------------------------------------------------------------------ data setup
console.log("resetting demo data ...");
await (await request.newContext()).post(`${API}/dev/reset?mode=demo`, { timeout: 180_000, headers: { "X-AgriConnect-Dev": "1" } });
const personas = (await (await ctxApi.get(`${API}/dev/personas`)).json()).personas;
const loginAs = async (name) => (await call("", "/dev/login-as", { user_id: personas.find((p) => p.name === name).id })).json.token;
const tok = {
  ravi: await loginAs("Ravi Gowda"), anitha: await loginAs("Anitha Reddy"),
  b1: await login("buyer1@agriconnect.demo"), b2: await login("buyer2@agriconnect.demo"), b3: await login("buyer3@agriconnect.demo"),
  admin: await login("admin@agriconnect.demo"),
};
const mkLot = async (crop, qty = 1000) => (await call(tok.ravi, "/listings", { crop, quantity_kg: qty, quality: "A", expected_price: 2200, min_price: 1800, publish: true, duration_minutes: 120, notes: "Fresh, hand-picked" })).json;
const bid = (t, id, price, term = "PICKUP", qty = 1000) => call(t, `/listings/${id}/bids`, { term, price, quantity_kg: qty });

const mine = (await call(tok.ravi, "/listings?mine=true")).json;
let wwLot = mine.find((l) => l.status === "LIVE")?.id;
for (const l of mine.filter((x) => ["LIVE", "ENDED"].includes(x.status))) { if ((await call(tok.ravi, `/listings/${l.id}/waitwise`)).status === 200) { wwLot = l.id; break; } }
console.log("waitwise lot", wwLot);
// warm the slow model endpoints once so the recording never waits on training
await call(tok.ravi, `/listings/${wwLot}/waitwise`); await call(tok.ravi, "/market/forecast?crop=Tomato&market=Kolar");
{
  const b = await chromium.launch({ channel: "chrome" }); const c = await b.newContext({ viewport: { width: W, height: H } });
  await c.addInitScript(([t]) => { localStorage.setItem("ac_token", t); localStorage.setItem("ac_lang", "en"); }, [tok.ravi]);
  const p = await c.newPage();
  for (const u of ["/market", `/listings/${wwLot}`, "/pools", "/agent", "/dashboard"]) { await p.goto(WEB + u); try { await p.waitForLoadState("networkidle", { timeout: 60000 }); } catch {} await sleep(2500); }
  await b.close();
}

// ------------------------------------------------------------------ scenes
const S = {};

S.a05_login = async (s) => {
  await s.nav("/login", 800);
  await s.until(0.06);
  await s.scroll(560, 3200); await s.until(0.2); await s.scroll(-560, 1600);          // show the one-click demo profiles
  await s.type(s.page.locator("#p"), "9000000001", 120);
  await s.until(0.34); await s.page.locator("#p").press("Enter");
  await s.page.getByTestId("demo-otp").waitFor({ timeout: 15000 }).catch(() => {});
  await s.until(0.46);
  await s.click(s.page.getByTestId("fill-otp"));
  await s.page.waitForURL(/dashboard/, { timeout: 25000 }).catch(() => {});
  await s.asUser(tok.ravi, "en"); await s.page.reload({ waitUntil: "networkidle" }).catch(() => {});
  await s.until(0.6); await s.move(900, 420, 20); await s.scroll(520, 4000); await s.until(0.82); await s.scroll(520, 4000);
};

S.a06_listing = async (s) => {
  await s.asUser(tok.ravi, "en"); await s.nav("/listings/new", 800);
  await s.until(0.08);
  await s.page.locator("#c").selectOption("Tomato").catch(() => {});
  await s.type(s.page.locator("#q"), "1000", 140);
  await s.until(0.3);
  await s.page.locator("#h").fill(new Date(Date.now() - 2 * 864e5).toISOString().slice(0, 10)).catch(() => {});
  await s.page.locator("#d").selectOption({ index: 1 }).catch(() => {});
  await s.scroll(300, 1500);
  await s.until(0.5); await s.type(s.page.locator("#e"), "2200", 140);
  await s.until(0.62); await s.type(s.page.locator("#m"), "1800", 140);
  await s.scroll(380, 2200); await s.until(0.8); await s.type(s.page.locator("#n"), "Fresh, hand-picked, packed in crates", 70);
  await s.until(0.96);
};

S.a07_bidding = async (s) => {
  const lot = (await mkLot("Tomato")).id;
  await s.asUser(tok.ravi, "en"); await s.nav(`/listings/${lot}`, 800);
  await s.until(0.08); await s.move(980, 300, 25);
  const plan = [[0.14, tok.b1, 2250, "PICKUP"], [0.24, tok.b2, 2290, "DELIVER"], [0.36, tok.b3, 2400, "DELIVER"], [0.46, tok.b1, 2330, "PICKUP"]];
  for (const [f, t, price, term] of plan) { await s.until(f); await bid(t, lot, price, term); await sleep(1500); }
  await s.until(0.56); await s.scroll(420, 2400);
  await s.until(0.72); await s.scroll(420, 2600);
  await s.until(0.9); await s.scroll(-300, 1500);
};

S.a08_waitwise = async (s) => {
  await s.asUser(tok.ravi, "en"); await s.nav(`/listings/${wwLot}`, 600);
  await s.page.getByRole("heading", { name: "WaitWise" }).waitFor({ timeout: 60000 }).catch(() => {});
  await s.page.getByRole("heading", { name: "WaitWise" }).scrollIntoViewIfNeeded().catch(() => {});
  await s.until(0.18); await s.scroll(300, 3000); await s.until(0.32); await s.scroll(260, 3000);
  await s.until(0.4); await s.nav("/market", 800);
  await s.page.getByText("How much each algorithm is trusted").waitFor({ timeout: 60000 }).catch(() => {});
  await s.page.getByRole("heading", { name: /PriceNet/ }).scrollIntoViewIfNeeded().catch(() => {});
  await s.until(0.62); await s.scroll(380, 3600); await s.until(0.82); await s.scroll(380, 3600);
};

S.a09_trust = async (s) => {
  await s.asUser(tok.admin, "en"); await s.nav("/admin", 600);
  await s.until(0.08); await s.click(s.page.getByRole("tab", { name: "TrustShield" }));
  await s.page.getByText("Swift Trade Hub").first().waitFor({ timeout: 60000 }).catch(() => {});
  await s.until(0.2); await s.scroll(430, 4200); await s.until(0.45); await s.scroll(430, 4200);
  // farmer's view: 'Check this bid'
  const lots4 = (await call(tok.anitha, "/listings?mine=true")).json; let hit = null;
  for (const l of lots4) { const ig = (await call(tok.anitha, `/listings/${l.id}/integrity`)).json; if (Object.values(ig?.bids ?? {}).some((x) => x.level !== "LOW")) { hit = l.id; break; } }
  await s.until(0.68);
  if (hit) { await s.asUser(tok.anitha, "en"); await s.nav(`/listings/${hit}`, 800); await s.page.getByText("Check this bid").first().waitFor({ timeout: 40000 }).catch(() => {}); await s.page.getByText("Check this bid").first().scrollIntoViewIfNeeded().catch(() => {}); await s.until(0.82); await s.scroll(240, 3000); }
};

S.a10_pool = async (s) => {
  await s.asUser(tok.ravi, "en"); await s.nav("/pools", 800);
  await s.until(0.12); await s.move(700, 300, 25); await s.scroll(380, 4200);
  await s.until(0.38); await s.scroll(420, 4200); await s.until(0.62); await s.scroll(-760, 2800);
  await s.until(0.8); await s.click(s.page.getByRole("button", { name: /Start a pool/ }));
  await s.until(0.97);
};

S.a11_agent = async (s) => {
  await s.asUser(tok.ravi, "en"); await s.nav("/agent", 800);
  await s.until(0.06); await s.type(s.page.getByLabel("Message").or(s.page.locator("input[placeholder]").last()), "Which bid is best?", 90);
  await s.page.getByRole("button", { name: "Send" }).click().catch(() => {});
  await s.until(0.32); await s.scroll(300, 2000);
  await s.until(0.5); await s.asUser(tok.ravi, "kn"); await s.nav("/dashboard", 800);
  await s.until(0.6); await s.scroll(380, 3200);
  await s.until(0.78); await s.asUser(tok.ravi, "ur"); await s.nav("/dashboard", 800); await s.scroll(380, 3000);
  await s.until(0.97);
};

S.a12_trade = async (s) => {
  const lot = (await mkLot("Onion")).id;
  await bid(tok.b1, lot, 2150, "PICKUP"); await bid(tok.b2, lot, 2260, "DELIVER");
  await s.asUser(tok.ravi, "en"); await s.nav(`/listings/${lot}`, 800);
  await s.until(0.1); await s.scroll(380, 2400);
  const acc = s.page.getByRole("button", { name: /^Accept/ }).first();
  await s.until(0.2); await s.click(acc);
  await s.until(0.3); await s.click(s.page.getByRole("button", { name: "Yes, accept" }));
  await sleep(2500);
  const txs = (await call(tok.ravi, "/transactions")).json; const tx = txs.sort((a, b) => b.id - a.id)[0]?.id;
  await s.until(0.42);
  if (tx) {
    await s.asUser(tok.b2, "en"); await s.nav(`/transactions/${tx}`, 800); await s.until(0.52);
    await s.click(s.page.getByRole("button", { name: /^Pay / })); await sleep(2500);
    await s.until(0.68); await s.scroll(360, 2600);
    await s.until(0.78); await s.asUser(tok.ravi, "en"); await s.nav("/rewards", 900); await s.scroll(300, 3000);
  }
  await s.until(0.97);
};

S.a13_tour = async (s) => {
  const stops = [["buyer", tok.b2, "/wallet", 0.0], ["buyer", tok.b2, "/listings", 0.12], ["ravi", tok.ravi, "/store", 0.24], ["ravi", tok.ravi, "/market", 0.36], ["ravi", tok.ravi, "/reports", 0.52], ["admin", tok.admin, "/admin", 0.68]];
  let first = true;
  for (const [_, t, u, f] of stops) {
    if (first) { await s.page.goto(WEB + "/login"); first = false; }
    await s.until(f); await s.asUser(t, "en"); await s.nav(u, 600); await s.move(700, 380, 20);
    await s.scroll(360, Math.max(2000, (s.T * 0.12 - 1.5) * 1000));
  }
  await s.until(0.8); await s.click(s.page.getByRole("tab", { name: "Audit log" })); await s.until(0.97);
};

S.a14_mobile = async (s) => {
  await s.asUser(tok.ravi, "en"); await s.nav("/dashboard", 800);
  await s.until(0.15); await s.scroll(500, 3000); await s.until(0.4); await s.nav("/pools", 800);
  await s.until(0.55); await s.scroll(420, 2600); await s.until(0.75); await s.nav(`/listings/${wwLot}`, 800); await s.scroll(380, 2600);
  await s.until(0.97);
};

// ------------------------------------------------------------------ runner
const browser = await chromium.launch({ channel: "chrome" });
const ids = Object.keys(S).filter((k) => only.length === 0 || only.includes(k));
for (const id of ids) {
  const T = D[id] + 1.0;
  const mobile = id === "a14_mobile";
  const vp = mobile ? { width: 390, height: 720 } : { width: W, height: H };
  const tmp = path.join(ROOT, "out", "tmp_" + id); fs.rmSync(tmp, { recursive: true, force: true });
  const ctx = await browser.newContext({ viewport: vp, recordVideo: { dir: tmp, size: vp }, deviceScaleFactor: 1 });
  await ctx.addInitScript(CURSOR);
  const page = await ctx.newPage();
  const s = new Scene(page, T);
  console.log("recording", id, T.toFixed(1) + "s");
  try { await S[id](s); } catch (e) { console.log("  scene error:", String(e).split("\n")[0]); }
  await s.until(1);
  await ctx.close();
  const f = fs.readdirSync(tmp).find((x) => x.endsWith(".webm"));
  fs.copyFileSync(path.join(tmp, f), path.join(clips, id + ".webm")); fs.rmSync(tmp, { recursive: true, force: true });
}
await browser.close();
// leave the demo in a clean state for the judges
await (await request.newContext()).post(`${API}/dev/reset?mode=demo`, { timeout: 180_000, headers: { "X-AgriConnect-Dev": "1" } });
console.log("done");
