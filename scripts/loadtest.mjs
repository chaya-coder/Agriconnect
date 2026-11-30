// Short load run (free tool: autocannon, run from frontend/node_modules). Writes docs/evidence/loadtest.json.
// Usage:  cd frontend && node ../scripts/loadtest.mjs      (API on :8000 with ALLOW_DEV_RESET=1)
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
// autocannon is a dev dependency of the frontend: resolve it from the current folder (run from frontend/)
const autocannon = createRequire(path.resolve("package.json"))("autocannon");

const API = "http://localhost:8000/api";
const j = async (p, body, tok) => (await fetch(API + p, { method: body ? "POST" : "GET", headers: { "Content-Type": "application/json", ...(tok ? { Authorization: "Bearer " + tok } : {}) }, body: body ? JSON.stringify(body) : undefined })).json();

await fetch(API + "/dev/reset", { method: "POST", headers: { "X-AgriConnect-Dev": "1" } });
const otp = await j("/auth/otp/request", { phone: "9000000001" });
const farmer = (await j("/auth/otp/verify", { phone: "9000000001", code: otp.demo_code })).token;
const listing = (await j("/listings", { crop: "Tomato", quantity_kg: 1000, quality: "A", expected_price: 2500, min_price: 1800, publish: true, duration_minutes: 600 }, farmer)).id;
const buyers = [];
for (const b of ["buyer1", "buyer2", "buyer3"]) buyers.push((await j("/auth/login", { email: `${b}@agriconnect.demo`, password: "Demo@1234" })).token);

const run = (title, opts) => new Promise((resolve) => autocannon({ url: API, duration: 8, connections: 20, ...opts, title }, (err, r) => resolve({ title, r })));
const summarize = ({ r }) => ({ rps: Math.round(r.requests.average), p50_ms: r.latency.p50, p99_ms: r.latency.p99, errors: r.errors, non2xx: r.non2xx, total: r.requests.total });

const results = {};
results["GET /health"] = summarize(await run("health", { url: API + "/health" }));
results["GET /listings (search)"] = summarize(await run("listings", { url: API + "/listings?crop=Tomato" }));
results["GET /market/prices"] = summarize(await run("prices", { url: API + "/market/prices?crop=Tomato" }));
results["GET /listings/{id}/book"] = summarize(await run("book", { url: `${API}/listings/${listing}/book`, headers: { Authorization: "Bearer " + buyers[0] } }));
// bid storm: 20 concurrent workers, 3 buyers, strictly increasing prices; ladder rejections (409) are expected and counted
const N = 400, CONC = 20; let counter = 0; const codes = {}, lat = []; const accepted = [];
const worker = async () => {
  while (true) {
    const i = counter++; if (i >= N) return;
    const price = 2000 + 5 * i, buyer = buyers[i % 3];
    const t0 = performance.now();
    const r = await fetch(`${API}/listings/${listing}/bids`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + buyer }, body: JSON.stringify({ term: "PICKUP", price, quantity_kg: 100 }) });
    lat.push(performance.now() - t0); codes[r.status] = (codes[r.status] ?? 0) + 1; if (r.status === 200) accepted.push(price); await r.arrayBuffer();
  }
};
const t0 = performance.now(); await Promise.all(Array.from({ length: CONC }, worker)); const secs = (performance.now() - t0) / 1000;
lat.sort((a, b) => a - b); const pct = (q) => Math.round(lat[Math.min(lat.length - 1, Math.floor(q * lat.length))]);
results["POST /bids (storm: 400 bids, 20 concurrent)"] = { rps: Math.round(N / secs), p50_ms: pct(0.5), p99_ms: pct(0.99), errors: (codes[500] ?? 0) + (codes[0] ?? 0), status_counts: codes, note: "200 = accepted, 409 = ladder rule (price too low at that moment)" };

// integrity after the storm: one active bid per buyer, the book top equals the highest accepted price, no server errors
const bids = await j(`/listings/${listing}/bids`, undefined, farmer);
const active = bids.filter((b) => b.status === "ACTIVE");
const top = Math.max(...active.map((b) => Number(b.price)));
const integrity = { total_bid_rows: bids.length, accepted_bids: accepted.length, active_bids: active.length,
  one_active_per_buyer_term: new Set(active.map((b) => b.buyer_id + b.term)).size === active.length,
  book_top_equals_highest_accepted: top === Math.max(...accepted), server_errors_500: codes[500] ?? 0 };
fs.mkdirSync("../docs/evidence", { recursive: true });
fs.writeFileSync("../docs/evidence/loadtest.json", JSON.stringify({ at: new Date().toISOString(), tool: "autocannon (20 connections, 8 s per endpoint)", results, integrity,
  note: "Single backend instance on a laptop CPU shared with other jobs; numbers show behaviour under load, not production capacity. 409 ladder rejections during the bid storm are expected." }, null, 1));
console.log(JSON.stringify({ results, integrity }, null, 1));
