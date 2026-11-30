import { expect, request, test } from "@playwright/test";
import { API, apiAs, sessionFor } from "./helpers";

// PriceNet + WaitWise (and later TrustShield / KrishiPool) in the browser, on the rich demo data.
test.beforeAll(async () => {
  const ctx = await request.newContext();
  expect((await ctx.post(`${API}/dev/reset?mode=demo`, { timeout: 120_000, headers: { "X-AgriConnect-Dev": "1" } })).ok()).toBeTruthy();
  await ctx.dispose();
});

async function farmerToken(phone: string) {
  let o = await apiAs("", "/auth/otp/request", { phone });
  if (!o.json.demo_code) { await new Promise((r) => setTimeout(r, 21_000)); o = await apiAs("", "/auth/otp/request", { phone }); }   // resend cooldown
  return (await apiAs("", "/auth/otp/verify", { phone, code: o.json.demo_code })).json.token as string;
}

test("market: PriceNet shows a range, algorithm weights, honest baseline label and real-data evidence", async ({ browser }) => {
  const ft = await farmerToken("9000000001");
  const { ctx, page } = await sessionFor(browser, ft);
  await page.goto("/market");
  const card = page.locator("section,div").filter({ has: page.getByRole("heading", { name: /PriceNet/ }) }).last();
  await expect(page.getByRole("heading", { name: /PriceNet/ })).toBeVisible({ timeout: 120_000 });   // first computation trains the models
  await expect(page.getByText("How much each algorithm is trusted")).toBeVisible({ timeout: 120_000 });
  await expect(page.getByText(/Showing the PriceNet ensemble|Showing the naive baseline/)).toBeVisible();
  await expect(page.getByText(/Tested on real government price history/)).toBeVisible();
  await expect(page.getByText(/of recent weeks \(target 80%\)/)).toBeVisible();
  await expect(page.getByText("Demo seed").first()).toBeVisible();                                  // synthetic seed series is labelled
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  void card; await ctx.close();
});

test("listing: WaitWise advises the farmer, responds to the urgency slider, and is hidden from buyers", async ({ browser }) => {
  const ft = await farmerToken("9000000001");
  const lots = (await apiAs(ft, "/listings?mine=true&status=ALL")).json;
  const mine = (Array.isArray(lots) ? lots : lots.items ?? []).filter((l: any) => ["LIVE", "ENDED"].includes(l.status));
  expect(mine.length).toBeGreaterThan(0);
  let target: any = null;
  for (const l of mine) { const r = await apiAs(ft, `/listings/${l.id}/waitwise`); if (r.status === 200) { target = l; break; } }
  expect(target, "a demo lot with active bids").toBeTruthy();
  const { ctx, page } = await sessionFor(browser, ft);
  await page.goto(`/listings/${target.id}`);
  await expect(page.getByRole("heading", { name: "WaitWise" })).toBeVisible({ timeout: 120_000 });
  await expect(page.getByText("Accept now", { exact: true })).toBeVisible();
  await expect(page.getByText(/Not guaranteed income/)).toBeVisible();
  await expect(page.getByText("If you wait")).toBeVisible();
  await page.locator("#urg").fill("1");                                                              // "I need cash soon" -> must not push the farmer to wait
  await expect(page.getByText("I need cash soon")).toBeVisible();
  await expect(page.getByText("Accept the best bid", { exact: true })).toBeVisible({ timeout: 30_000 });
  await ctx.close();
  const bt = (await apiAs("", "/auth/login", { email: "buyer1@agriconnect.demo", password: "Demo@1234" })).json.token;
  expect((await apiAs(bt, `/listings/${target.id}/waitwise`)).status).toBe(403);
});

test("TrustShield: admin risk queue explains the flagged buyer and reviews are audited; farmer sees the flag on the bid", async ({ browser }) => {
  const at = (await apiAs("", "/auth/login", { email: "admin@agriconnect.demo", password: "Demo@1234" })).json.token;
  const { ctx, page } = await sessionFor(browser, at);
  await page.goto("/admin");
  await page.getByRole("tab", { name: "TrustShield" }).click();
  await expect(page.getByRole("heading", { name: /TrustShield/ })).toBeVisible({ timeout: 60_000 });
  const card = page.locator("li").filter({ hasText: "Swift Trade Hub" }).first();
  await expect(card).toBeVisible();
  await expect(card.getByText("High risk")).toBeVisible();
  await expect(card.getByText(/raised its own bid \d+ times? in a row/).first()).toBeVisible();
  await expect(page.getByText(/not an accusation|not a measurement of AgriConnect itself/).first()).toBeVisible();
  await expect(page.getByText("Combined (stacked)")).toBeVisible();
  expect(await page.locator("li").filter({ hasText: "Pune Agro Exports" }).count()).toBe(0);                // ordinary buyers are not flagged
  await card.getByRole("button", { name: "Keep watching" }).click();
  await expect(card.getByText(/Reviewed: watch/)).toBeVisible();
  const audit = (await apiAs(at, "/admin/audit")).json;
  expect(audit.some((a: any) => a.action === "trustshield_review")).toBeTruthy();
  await ctx.close();
  // farmer side: the flagged buyer's bid carries a "Check this bid" badge with the reason
  const ft = await farmerToken("9000000004");
  const lots = (await apiAs(ft, "/listings?mine=true&status=ALL")).json;
  let found = false;
  const { ctx: c2, page: p2 } = await sessionFor(browser, ft);
  for (const l of lots.filter((x: any) => ["LIVE", "ENDED", "SOLD"].includes(x.status))) {
    const integ = (await apiAs(ft, `/listings/${l.id}/integrity`)).json;
    if (Object.values(integ.bids ?? {}).some((b: any) => b.level !== "LOW")) {
      await p2.goto(`/listings/${l.id}`);
      await expect(p2.getByText("Check this bid").first()).toBeVisible({ timeout: 60_000 });
      await expect(p2.getByText(/A signal to look closer/).first()).toBeVisible();
      found = true; break;
    }
  }
  expect(found, "a lot with a flagged bid").toBeTruthy();
  await c2.close();
});

test("KrishiPool: join a nearby pool, truckload reached, the lead lists one lot, statement hidden from outsiders", async ({ browser }) => {
  await (await request.newContext()).post(`${API}/dev/reset?mode=demo`, { timeout: 120_000, headers: { "X-AgriConnect-Dev": "1" } });
  const rt = await farmerToken("9000000001");                                     // Ravi (Shivamogga)
  const { ctx, page } = await sessionFor(browser, rt);
  await page.goto("/pools");
  await expect(page.getByRole("heading", { name: "Pools near you" })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText(/Tomato · lead Ravi/)).toBeVisible();               // his existing pooled lot, with a member table
  await expect(page.getByText("Lakshmi Devi").first()).toBeVisible();
  const rice = page.locator("div.rounded-3xl, div").filter({ hasText: /Rice · lead Lakshmi Devi/ }).last();
  await page.getByRole("button", { name: "Join this pool" }).click();
  await page.locator("#pq").fill("700"); await page.locator("#pm").fill("2250");
  await page.getByRole("button", { name: "Confirm: join this pool" }).click();
  await expect(page.getByText("You joined the pool")).toBeVisible();
  await expect(page.getByText(/Truckload reached/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Leave pool" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Lock and list/ })).toHaveCount(0);       // Ravi is not the lead of the Rice pool, and his Tomato pool is already listed
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  void rice; await ctx.close();
  // the lead (Lakshmi) lists it
  const lt = await farmerToken("9000000002");
  const { ctx: c2, page: p2 } = await sessionFor(browser, lt);
  await p2.goto("/pools");
  const lock = p2.getByRole("button", { name: /Lock and list/ });
  await expect(lock).toBeEnabled({ timeout: 30_000 });
  await lock.click();
  await expect(p2.getByText("Pool listed as one lot")).toBeVisible();
  await expect(p2.getByText("Live as one lot").first()).toBeVisible();
  await c2.close();
  // an outsider far away cannot see or join it
  const far = await farmerToken("9000000005");                                    // Coimbatore
  expect((await apiAs(far, "/pools")).json.nearby.length).toBe(0);
  const bt = (await apiAs("", "/auth/login", { email: "buyer1@agriconnect.demo", password: "Demo@1234" })).json.token;
  expect((await apiAs(bt, "/pools")).status).toBe(403);
});
