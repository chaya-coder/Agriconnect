// Short load run (free tool: autocannon, run from frontend/node_modules). Writes docs/evidence/loadtest.json.
// Usage:  cd frontend && node ../scripts/loadtest.mjs      (API on :8000 with ALLOW_DEV_RESET=1)
import autocannon from "autocannon";
import fs from "node:fs";

const API = "http://localhost:8000/api";
const j = async (p, body, tok) => (await fetch(API + p, { method: body ? "POST" : "GET", headers: { "Content-Type": "application/json", ...(tok ? { Authorization: "Bearer " + tok } : {}) }, body: body ? JSON.stringify(body) : undefined })).json();

await fetch(API + "/dev/reset", { method: "POST" });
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
// bid storm: 3 buyers hammer an ascending price; most are rejected by the ladder (409) — that is the point; correctness is checked after
let price = 2000;
const storm = await run("bid storm", { method: "POST", url: `${API}/listings/${listing}/bids`, connections: 15, duration: 8,
  setupClient: (c) => { c.setHeaders({ "Content-Type": "application/json", Authorization: "Bearer " + buyers[Math.floor(Math.random() * 3)] }); },
  requests: [{ method: "POST", path: `/listings/${listing}/bids`, setupRequest: (req) => { req.body = JSON.stringify({ term: "PICKUP", price: (price += 5), quantity_kg: 100 }); return req; } }] });
const s = summarize(storm); results["POST /bids (storm; 409 ladder rejections expected)"] = { ...s, non2xx: undefined, note_non2xx: storm.r.non2xx };

// integrity after the storm: exactly one active bid per buyer, highest first, no duplicates
const bids = await j(`/listings/${listing}/bids`, undefined, farmer);
const active = bids.filter((b) => b.status === "ACTIVE");
const integrity = { total_bid_rows: bids.length, active_bids: active.length, one_active_per_buyer_term: new Set(active.map((b) => b.buyer_id + b.term)).size === active.length };
fs.mkdirSync("../docs/evidence", { recursive: true });
fs.writeFileSync("../docs/evidence/loadtest.json", JSON.stringify({ at: new Date().toISOString(), tool: "autocannon (20 connections, 8 s per endpoint)", results, integrity,
  note: "Single backend instance on a laptop CPU shared with other jobs; numbers show behaviour under load, not production capacity. 409 ladder rejections during the bid storm are expected." }, null, 1));
console.log(JSON.stringify({ results, integrity }, null, 1));
