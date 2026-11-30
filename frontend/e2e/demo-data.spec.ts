import { expect, test, type Page } from "@playwright/test";
import { API, apiAs, loginToken, sessionFor } from "./helpers";
import { request } from "@playwright/test";

// With the rich demo dataset loaded, NO seeded persona may see an empty state on ANY page, and every chart must have data.
// (Brand-new accounts legitimately start empty; they are covered by the friendly empty states, not by this test.)
const EMPTY = /(No data yet|Nothing listed yet|No active bids yet|No messages yet|No notifications yet|No transactions yet|No accepted bids yet|No wallet activity yet|No orders yet|No offers yet|No products yet|No lots match|No points yet|No bids yet|No live lots|No audit entries|No users|No listings|No bids$|Not enough history|No products found|No entries)/i;

test.beforeAll(async () => {
  const ctx = await request.newContext();
  const r = await ctx.post(`${API}/dev/reset?mode=demo`, { timeout: 120_000, headers: { "X-AgriConnect-Dev": "1" } });
  expect(r.ok()).toBeTruthy();
  await ctx.dispose();
});

async function farmerToken(phone: string) {
  const o = await apiAs("", "/auth/otp/request", { phone });
  return (await apiAs("", "/auth/otp/verify", { phone, code: o.json.demo_code })).json.token as string;
}

async function check(page: Page, route: string, who: string, opts: { charts?: number; noTables?: boolean } = {}) {
  await page.goto(route);
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(400);
  const text = await page.locator("main").innerText();
  const hit = text.match(EMPTY);
  expect(hit, `${who} ${route}: empty state shown ("${hit?.[0]}")`).toBeNull();
  const canvases = await page.locator("main canvas").count();
  if (opts.charts) expect(canvases, `${who} ${route}: expected ${opts.charts} charts`).toBeGreaterThanOrEqual(opts.charts);
  // every dashboard chart has its screen-reader data table with real rows (market charts have a text label instead)
  for (let i = 0; i < (opts.noTables ? 0 : canvases); i++) {
    const rows = await page.locator("main .sr-only table").nth(i).locator("tbody tr").count();
    expect(rows, `${who} ${route}: chart ${i} has no data rows`).toBeGreaterThan(0);
  }
  expect(await page.locator("main").innerText()).not.toMatch(/Something went wrong/);
}

const FARMERS = ["9000000001", "9000000002", "9000000003", "9000000004", "9000000005", "9000000006"];
for (const phone of FARMERS) {
  test(`farmer ${phone}: all pages populated`, async ({ browser }) => {
    const tok = await farmerToken(phone);
    const s = await sessionFor(browser, tok);
    await check(s.page, "/dashboard", phone, { charts: 4 });
    await check(s.page, "/rewards", phone, { charts: 1 });
    await check(s.page, "/store/orders", phone);
    await check(s.page, "/reports", phone, { charts: 4 });
    await check(s.page, "/market", phone, { charts: 2, noTables: true });
    await check(s.page, "/store", phone);
    await check(s.page, "/listings", phone);
    // bell dropdown has items
    await s.page.goto("/dashboard"); await s.page.getByRole("button", { name: /Notifications/ }).click();
    await expect(s.page.getByText("No notifications yet")).toHaveCount(0);
    // every kind of lot: live (order book + chart + FairDeal + chat), sold (final comparison + chat), unsold
    const mine = (await apiAs(tok, "/listings?mine=true")).json as any[];
    for (const status of ["LIVE", "SOLD", "UNSOLD"]) {
      const li = mine.find((l) => l.status === status);
      if (!li) continue;
      await check(s.page, `/listings/${li.id}`, `${phone} ${status} lot`);
      await expect(s.page.getByRole("heading", { name: "FairDeal" })).toBeVisible();
      await expect(s.page.getByText("You keep (per quintal)").first()).toBeVisible();
    }
    await s.ctx.close();
  });
}

for (const [email, n] of [["buyer1", 1], ["buyer2", 2], ["buyer3", 3], ["buyer5", 5], ["buyer6", 6]] as const) {
  test(`buyer ${email}: all pages populated`, async ({ browser }) => {
    const tok = await loginToken(`${email}@agriconnect.demo`);
    const s = await sessionFor(browser, tok);
    await check(s.page, "/buyer", email, { charts: 3 });
    await check(s.page, "/wallet", email, { charts: 1 });
    await check(s.page, "/reports", email, { charts: 3 });
    await check(s.page, "/store/orders", email);
    await check(s.page, "/listings", email);
    await check(s.page, "/market", email, { charts: 2, noTables: true });
    const live = ((await apiAs(tok, "/listings")).json as any[])[0];
    await check(s.page, `/listings/${live.id}`, `${email} live lot`);
    await expect(s.page.getByText("Live order book")).toBeVisible();
    await expect(s.page.getByRole("img", { name: /Chart of bid prices/ })).toBeVisible();
    await s.ctx.close();
  });
}

test("admin: overview charts, every table and report populated", async ({ browser }) => {
  const s = await sessionFor(browser, await loginToken("admin@agriconnect.demo"));
  await s.page.goto("/admin");
  await expect(s.page.getByRole("heading", { name: "Bids per day (14 days)" })).toBeVisible();
  await check(s.page, "/admin", "admin overview", { charts: 6 });
  for (const tab of ["Users", "Listings", "Bids", "Transactions", "Audit log"]) {
    await s.page.getByRole("tab", { name: tab }).click();
    await s.page.waitForTimeout(500);
    const text = await s.page.locator("main").innerText();
    expect(text.match(EMPTY), `admin ${tab}`).toBeNull();
    expect(await s.page.getByRole("row").count(), `admin ${tab} rows`).toBeGreaterThan(5);
  }
  await check(s.page, "/reports", "admin", { charts: 6 });
  await s.ctx.close();
});

for (const email of ["agrotech", "kisan", "newco"]) {
  test(`company ${email}: dashboard and report populated`, async ({ browser }) => {
    const s = await sessionFor(browser, await loginToken(`${email}@agriconnect.demo`));
    await check(s.page, "/company", email, { charts: 3 });
    await check(s.page, "/reports", email, { charts: 3 });
    await s.ctx.close();
  });
}

test("market intelligence: every crop has prices, history, forecast and demand", async ({ browser }) => {
  const s = await sessionFor(browser, await farmerToken("9000000001"));
  for (const crop of ["Tomato", "Onion", "Rice", "Wheat", "Cotton", "Sugarcane"]) {
    await s.page.goto("/market");
    await s.page.getByLabel("Crop").selectOption(crop);
    await s.page.waitForLoadState("networkidle");
    await s.page.waitForTimeout(700);
    const text = await s.page.locator("main").innerText();
    expect(text.match(EMPTY), `market ${crop}`).toBeNull();
    expect(await s.page.locator("main canvas").count(), `market ${crop} charts`).toBeGreaterThanOrEqual(2);
    expect(text).toMatch(/Time-ordered validation/);
  }
  await s.ctx.close();
});

test("CSV export and print view exist on the report page", async ({ browser }) => {
  const s = await sessionFor(browser, await farmerToken("9000000001"));
  await s.page.goto("/reports");
  await expect(s.page.getByRole("button", { name: "Print / Save as PDF" })).toBeVisible();
  const [dl] = await Promise.all([s.page.waitForEvent("download"), s.page.getByRole("button", { name: "Download CSV" }).click()]);
  expect(dl.suggestedFilename()).toMatch(/agriconnect-farmer-transactions\.csv/);
  await s.ctx.close();
});

test("profile switcher: one-click sign-in for every role, credentials shown, header switching", async ({ browser }) => {
  const ctx = await browser.newContext();
  await ctx.addInitScript(() => localStorage.setItem("ac_lang", "en"));
  const page = await ctx.newPage();
  await page.goto("/login?role=buyer");
  await expect(page.getByRole("heading", { name: "Demo accounts" })).toBeVisible();
  await expect(page.getByText("Demo@1234").first()).toBeVisible();                       // credentials are visible and copyable
  await expect(page.getByText("9000000001")).toBeVisible();
  await page.getByRole("button", { name: /^Bengaluru Fresh Mart/ }).click();             // one click, no typing
  await page.waitForURL(/\/buyer/);
  await expect(page.getByRole("heading", { name: "Bengaluru Fresh Mart" })).toBeVisible();
  for (const [name, url] of [["Platform Admin", /\/admin/], ["AgroTech Rep", /\/company/], ["Ravi Gowda", /\/dashboard/], ["Davangere Wholesale Traders", /\/buyer/]] as const) {
    await page.evaluate(() => localStorage.setItem("ac_lang", "en")); await page.reload();   // signing in applies the farmer's saved language; keep selectors stable
    await page.getByRole("button", { name: "Switch profile" }).click();
    await page.getByRole("dialog", { name: "Switch profile" }).getByRole("button", { name: new RegExp("^" + name) }).click();
    await page.waitForURL(url);
  }
  await page.getByRole("button", { name: "Switch profile" }).click();
  await page.getByRole("button", { name: "Credentials" }).click();
  await expect(page.getByRole("dialog").getByText("buyer1@agriconnect.demo")).toBeVisible();
  await ctx.close();
});
