import { test, type Page } from "@playwright/test";
import fs from "node:fs";
import { apiAs, loginToken, resetDb, sessionFor } from "../e2e/helpers";

// Captures README screenshots from a freshly seeded database with a realistic trading history (all demo data).
const OUT = "../docs/screenshots";
fs.mkdirSync(OUT, { recursive: true });

async function shot(p: Page, name: string) { await p.waitForLoadState("networkidle"); await p.waitForTimeout(600); await p.screenshot({ path: `${OUT}/${name}.png` }); }

test("capture screens", async ({ browser }) => {
  await resetDb();
  const o = await apiAs("", "/auth/otp/request", { phone: "9000000001" });
  const ft = (await apiAs("", "/auth/otp/verify", { phone: "9000000001", code: o.json.demo_code })).json.token;
  const b = { b1: await loginToken("buyer1@agriconnect.demo"), b2: await loginToken("buyer2@agriconnect.demo"), b3: await loginToken("buyer3@agriconnect.demo") };
  const mk = async (crop: string, qty: number, exp: number, min: number) => (await apiAs(ft, "/listings", { crop, quantity_kg: qty, quality: "A", expected_price: exp, min_price: min, publish: true, duration_minutes: 600, description: "Fresh, graded, crates of 20 kg" })).json.id;
  // a completed sale (points confirmed, wallet used), a pending one, and a live lot with competing bids
  const l1 = await mk("Tomato", 1000, 2500, 1800);
  await apiAs(b.b1, `/listings/${l1}/bids`, { term: "PICKUP", price: 2000, quantity_kg: 1000 });
  const w = await apiAs(b.b2, `/listings/${l1}/bids`, { term: "PICKUP", price: 2200, quantity_kg: 1000 });
  const t1 = (await apiAs(ft, `/bids/${w.json.id}/accept`, {})).json.transaction_id;
  const ti = await apiAs(b.b2, "/wallet/topup", { amount: 50000 }); await apiAs(b.b2, `/wallet/sandbox/pay/${ti.json.intent_id}`, {});
  await apiAs(b.b2, `/transactions/${t1}/pay`, {}); await apiAs(ft, `/transactions/${t1}/dispatch`, {}); await apiAs(b.b2, `/transactions/${t1}/complete`, { as_described: true });
  const l2 = await mk("Onion", 2000, 1700, 1200);
  const w2 = await apiAs(b.b1, `/listings/${l2}/bids`, { term: "PICKUP", price: 1500, quantity_kg: 2000 }); await apiAs(ft, `/bids/${w2.json.id}/accept`, {});
  const live = await mk("Tomato", 800, 2600, 1900);
  await apiAs(b.b1, `/listings/${live}/bids`, { term: "PICKUP", price: 2250, quantity_kg: 800 });
  await apiAs(b.b3, `/listings/${live}/bids`, { term: "DELIVER", price: 2400, quantity_kg: 800 });
  await apiAs(b.b2, `/listings/${live}/bids`, { term: "PICKUP", price: 2300, quantity_kg: 800 });
  await apiAs(b.b2, `/listings/${live}/chat`, { text: "Can you keep 200 kg for pickup on Friday?" });

  const view = { width: 1280, height: 800 };
  const open = async (token: string, lang = "en", vp = view) => { const s = await sessionFor(browser, token, lang); await s.page.setViewportSize(vp); return s.page; };

  // public
  let p = await browser.newPage({ viewport: view }); await p.addInitScript(() => localStorage.setItem("ac_lang", "en"));
  await p.goto("/"); await shot(p, "01-landing");
  await p.goto("/register"); await p.locator('button[lang="kn"]').click(); await shot(p, "02-register-language-kannada");
  await p.close();

  // farmer
  p = await open(ft);
  await p.goto("/dashboard"); await shot(p, "03-farmer-dashboard");
  await p.goto("/listings/new"); await shot(p, "04-new-listing");
  await p.goto(`/listings/${live}`); await shot(p, "05-live-bidding-fairdeal");
  await p.evaluate(() => window.scrollTo(0, 900)); await p.waitForTimeout(400); await p.screenshot({ path: `${OUT}/05b-order-book-chart.png` });
  await p.goto(`/transactions/${t1}`); await shot(p, "06-transaction-completed");
  await p.goto("/rewards"); await shot(p, "07-rewards");
  await p.goto("/store"); await shot(p, "08-store");
  await p.goto("/market"); await shot(p, "09-market-intelligence");
  await p.goto("/agent"); await p.getByLabel("Message").fill("Which bid is best?"); await p.getByRole("button", { name: "Send" }).click(); await p.waitForTimeout(1200); await shot(p, "10-agent");
  await p.goto("/reports"); await shot(p, "11-report");
  // buyer
  p = await open(b.b2);
  await p.goto("/wallet"); await shot(p, "12-buyer-wallet");
  await p.goto(`/listings/${live}`); await shot(p, "13-buyer-bid-form");
  // admin + company
  p = await open(await loginToken("admin@agriconnect.demo")); await p.goto("/admin"); await shot(p, "14-admin-overview");
  p = await open(await loginToken("agrotech@agriconnect.demo")); await p.goto("/company"); await shot(p, "15-company");
  // languages: Kannada, Urdu (RTL), mobile 360
  p = await open(ft, "kn"); await p.goto("/dashboard"); await shot(p, "16-kannada-dashboard");
  p = await open(ft, "ur"); await p.goto("/dashboard"); await shot(p, "17-urdu-rtl-dashboard");
  p = await open(ft, "en", { width: 360, height: 740 }); await p.goto("/dashboard"); await shot(p, "18-mobile-360-dashboard");
  await p.goto(`/listings/${live}`); await shot(p, "19-mobile-360-bidding");
});
