import { test, type Page } from "@playwright/test";
import fs from "node:fs";
import { apiAs, loginToken, resetDb, sessionFor } from "../e2e/helpers";

// Captures README screenshots from a freshly seeded database with a realistic trading history (all demo data).
const OUT = "../docs/screenshots";
fs.mkdirSync(OUT, { recursive: true });

async function shot(p: Page, name: string) { await p.waitForLoadState("networkidle"); await p.waitForTimeout(600); await p.screenshot({ path: `${OUT}/${name}.png` }); }

test("capture screens", async ({ browser }) => {
  // rich demo dataset (6 farmers, 7 buyers, 36 lots, 30 days of history): every screen is populated
  const ctx0 = await (await import("@playwright/test")).request.newContext();
  await ctx0.post("http://localhost:8000/api/dev/reset?mode=demo", { timeout: 120_000, headers: { "X-AgriConnect-Dev": "1" } }); await ctx0.dispose();
  const o = await apiAs("", "/auth/otp/request", { phone: "9000000001" });
  const ft = (await apiAs("", "/auth/otp/verify", { phone: "9000000001", code: o.json.demo_code })).json.token;
  const b = { b1: await loginToken("buyer1@agriconnect.demo"), b2: await loginToken("buyer2@agriconnect.demo"), b3: await loginToken("buyer3@agriconnect.demo") };
  const mine = (await apiAs(ft, "/listings?mine=true")).json as any[];
  const live = mine.find((l) => l.status === "LIVE").id;
  const sold = mine.find((l) => l.status === "SOLD").id;
  const t1 = ((await apiAs(ft, "/transactions")).json as any[]).find((t) => t.status === "COMPLETED").id;

  const view = { width: 1280, height: 800 };
  const open = async (token: string, lang = "en", vp = view) => { const s = await sessionFor(browser, token, lang); await s.page.setViewportSize(vp); return s.page; };

  // public
  let p = await browser.newPage({ viewport: view }); await p.addInitScript(() => localStorage.setItem("ac_lang", "en"));
  await p.goto("/"); await shot(p, "01-landing");
  await p.goto("/register"); await p.locator("#lang").selectOption("kn"); await p.locator("#p").fill("9876500123"); await p.locator("#p").press("Enter"); await p.getByTestId("demo-otp").waitFor(); await shot(p, "02-sign-in-kannada-otp");
  await p.close();

  // farmer
  p = await open(ft);
  await p.goto("/dashboard"); await shot(p, "03-farmer-dashboard");
  await p.goto("/listings/new"); await shot(p, "04-new-listing");
  await p.goto(`/listings/${live}`); await shot(p, "05-live-bidding-fairdeal");
  await p.goto(`/listings/${sold}`); await shot(p, "05c-sold-lot-final-comparison");
  await p.evaluate(() => window.scrollTo(0, 900)); await p.waitForTimeout(400); await p.screenshot({ path: `${OUT}/05b-order-book-chart.png` });
  await p.goto(`/transactions/${t1}`); await shot(p, "06-transaction-completed");
  await p.goto("/rewards"); await shot(p, "07-rewards");
  await p.goto("/store"); await shot(p, "08-store");
  await p.goto("/market"); await shot(p, "09-market-intelligence");
  await p.goto("/agent"); await p.getByLabel("Message").fill("Which bid is best?"); await p.getByRole("button", { name: "Send" }).click(); await p.waitForTimeout(1200); await shot(p, "10-agent");
  await p.goto("/reports"); await shot(p, "11-report");
  // new features: WaitWise, PriceNet, KrishiPool (farmer Ravi)
  let ww = live; for (const l of mine.filter((x) => ["LIVE", "ENDED"].includes(x.status))) { if ((await apiAs(ft, `/listings/${l.id}/waitwise`)).status === 200) { ww = l.id; break; } }
  await p.goto(`/listings/${ww}`); await p.getByRole("heading", { name: "WaitWise" }).waitFor({ timeout: 120_000 });
  await p.getByRole("heading", { name: "WaitWise" }).scrollIntoViewIfNeeded(); await p.waitForTimeout(500); await p.screenshot({ path: `${OUT}/20-waitwise.png` });
  await p.goto("/market"); await p.getByText("How much each algorithm is trusted").waitFor({ timeout: 120_000 });
  await p.getByRole("heading", { name: /PriceNet/ }).scrollIntoViewIfNeeded(); await p.waitForTimeout(500); await p.screenshot({ path: `${OUT}/21-pricenet.png` });
  await p.goto("/pools"); await shot(p, "24-krishipool");
  // buyer
  p = await open(b.b2);
  await p.goto("/wallet"); await shot(p, "12-buyer-wallet");
  await p.goto(`/listings/${live}`); await shot(p, "13-buyer-bid-form");
  // admin + company
  const at = await loginToken("admin@agriconnect.demo");
  p = await open(at); await p.goto("/admin"); await shot(p, "14-admin-overview");
  await p.getByRole("tab", { name: "TrustShield" }).click(); await p.getByText("Swift Trade Hub").first().waitFor({ timeout: 60_000 }); await shot(p, "22-trustshield-admin");
  { const o4 = await apiAs("", "/auth/otp/request", { phone: "9000000004" }); const f4 = (await apiAs("", "/auth/otp/verify", { phone: "9000000004", code: o4.json.demo_code })).json.token;
    const lots4 = (await apiAs(f4, "/listings?mine=true")).json as any[];
    for (const l of lots4) { const ig = (await apiAs(f4, `/listings/${l.id}/integrity`)).json; if (Object.values(ig.bids ?? {}).some((x: any) => x.level !== "LOW")) { p = await open(f4); await p.goto(`/listings/${l.id}`); await p.getByText("Check this bid").first().waitFor({ timeout: 60_000 }); await shot(p, "23-check-this-bid"); break; } } }
  p = await open(await loginToken("agrotech@agriconnect.demo")); await p.goto("/company"); await shot(p, "15-company");
  // languages: Kannada, Urdu (RTL), mobile 360
  p = await open(ft, "kn"); await p.goto("/dashboard"); await shot(p, "16-kannada-dashboard");
  p = await open(ft, "ur"); await p.goto("/dashboard"); await shot(p, "17-urdu-rtl-dashboard");
  p = await open(ft, "en", { width: 360, height: 740 }); await p.goto("/dashboard"); await shot(p, "18-mobile-360-dashboard");
  await p.goto(`/listings/${live}`); await shot(p, "19-mobile-360-bidding");
  await p.goto("/pools"); await shot(p, "25-mobile-360-krishipool");
});
