import { expect, request, test } from "@playwright/test";
import { API, apiAs, sessionFor } from "./helpers";

// PriceNet + WaitWise (and later TrustShield / KrishiPool) in the browser, on the rich demo data.
test.beforeAll(async () => {
  const ctx = await request.newContext();
  expect((await ctx.post(`${API}/dev/reset?mode=demo`, { timeout: 120_000 })).ok()).toBeTruthy();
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
