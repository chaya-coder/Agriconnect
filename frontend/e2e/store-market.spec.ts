import { expect, test } from "@playwright/test";
import { apiAs, loginToken, resetDb, sessionFor } from "./helpers";

async function farmerToken(phone = "9000000001") {
  const o = await apiAs("", "/auth/otp/request", { phone });
  return (await apiAs("", "/auth/otp/verify", { phone, code: o.json.demo_code, name: "Ravi" })).json.token as string;
}

test.beforeEach(async () => { await resetDb(); });

test("E5 company offer -> farmer compares, redeems points, orders, tracks", async ({ browser }) => {
  const company = await sessionFor(browser, await loginToken("agrotech@agriconnect.demo"));
  await company.page.goto("/company");
  await company.page.getByRole("button", { name: "New offer" }).click();
  await company.page.getByLabel("Product").selectOption({ label: "Mini Power Tiller 7 HP" });
  await company.page.getByLabel("Offer title").fill("Tiller harvest bonus");
  await company.page.getByLabel("Discount %").fill("12");
  await company.page.getByRole("button", { name: "Publish offer" }).click();
  await expect(company.page.getByText("Offer published")).toBeVisible();
  await expect(company.page.getByText("Tiller harvest bonus")).toBeVisible();

  const ft = await farmerToken();
  const f = await sessionFor(browser, ft);
  await f.page.goto("/store");
  await expect(f.page.getByText("Recommended for your crops")).toBeVisible();
  // the new offer shows up with its badge
  await expect(f.page.getByRole("heading", { name: "Mini Power Tiller 7 HP" })).toBeVisible();
  await expect(f.page.getByText("12% company offer")).toBeVisible();
  // compare up to 3 products
  const cards = f.page.locator("li").filter({ has: f.page.getByRole("button", { name: "Compare" }) });
  await cards.filter({ hasText: "Battery Knapsack Sprayer" }).getByRole("button", { name: "Compare" }).click();
  await cards.filter({ hasText: "Manual Knapsack Sprayer" }).getByRole("button", { name: "Compare" }).click();
  await cards.filter({ hasText: "Mini Power Tiller" }).getByRole("button", { name: "Compare" }).click();
  await cards.filter({ hasText: "Drip Irrigation" }).getByRole("button", { name: "Compare" }).click();
  await expect(f.page.getByText("You can compare up to 3 products")).toBeVisible();        // 4th refused
  await f.page.getByRole("button", { name: "Compare now" }).click();
  await expect(f.page.getByRole("dialog").getByText("warranty")).toBeVisible();
  await f.page.keyboard.press("Escape");

  // redeem points on an order (1 point = Rs 1, capped at 20 %)
  const before = (await apiAs(ft, "/me")).json.points.available;
  expect(before).toBe(50);
  const q = (await apiAs(ft, "/store/quote?product_id=5&qty=1&use_points=999")).json;
  expect(q.points_used).toBe(50);                                                          // capped by balance, 20 % cap is larger here
  expect(Number(q.total)).toBeCloseTo(Number(q.list_total) - Number(q.farmer_discount) - Number(q.offer_discount) - 50, 2);
  await cards.filter({ hasText: "Battery Knapsack Sprayer" }).getByRole("button", { name: "Buy" }).click();
  await f.page.getByRole("button", { name: "Max" }).click();
  await f.page.getByLabel("Delivery address").fill("Hosahalli, Shivamogga 577201");
  await f.page.getByRole("button", { name: "Place order" }).click();
  await expect(f.page.getByText("Order placed")).toBeVisible();
  expect((await apiAs(ft, "/me")).json.points.available).toBe(0);                          // points redeemed through the ledger
  expect((await apiAs(ft, "/store/orders", undefined, "POST")).status).toBeGreaterThan(399);  // wrong method guarded

  // tracking: company advances, farmer sees it
  await f.page.goto("/store/orders");
  await expect(f.page.getByText("Battery Knapsack Sprayer")).toBeVisible();
  await expect(f.page.getByText("50 points used")).toBeVisible();
  await company.page.reload();
  await company.page.getByRole("button", { name: /Mark Packed/ }).click();
  await expect(company.page.getByText("Status updated")).toBeVisible();
  await f.page.reload();
  await expect(f.page.getByText("Packed").first()).toBeVisible();
  // company sees the redemption
  await company.page.reload();
  await expect(company.page.getByText(/1 redemptions/)).toBeVisible();
  // negative balance impossible
  expect((await apiAs(ft, "/store/quote?product_id=5&qty=1&use_points=100")).json.points_used).toBe(0);
});

test("E8 market dashboard shows sources, history, trend, forecast and labels", async ({ browser }) => {
  const f = await sessionFor(browser, await farmerToken());
  await f.page.goto("/market");
  await expect(f.page.getByRole("heading", { name: "Market intelligence" })).toBeVisible();
  await expect(f.page.getByText("Demo seed data")).toBeVisible();                           // synthetic data is labelled
  await f.page.getByLabel("Crop").selectOption("Onion");
  await expect(f.page.getByRole("heading", { name: "Prices across markets" })).toBeVisible();
  await expect(f.page.getByRole("row").filter({ hasText: "Kolar" }).first()).toBeVisible();
  await expect(f.page.getByText(/Source: Demo seed \(synthetic\)/)).toBeVisible();           // source shown
  await expect(f.page.getByText("vs 4 weeks")).toBeVisible();
  await expect(f.page.getByRole("heading", { name: /Historical vs current/ })).toBeVisible();
  await expect(f.page.getByRole("img", { name: "Price history chart" })).toBeVisible();      // history
  await expect(f.page.getByText("Forecast", { exact: true }).first()).toBeVisible();
  await expect(f.page.getByText(/Time-ordered validation/)).toBeVisible();                   // honest evaluation
  await expect(f.page.getByRole("cell", { name: "Naive baseline" }).first()).toBeVisible();
  await expect(f.page.getByText("MAE").first()).toBeVisible();
  await expect(f.page.getByText(/not a guarantee/i)).toBeVisible();
  await expect(f.page.getByText("Proxy", { exact: true })).toBeVisible();                                     // demand proxy label
  await expect(f.page.getByRole("heading", { name: "Where to sell" })).toBeVisible();
  // API truth: model is only shown when it beats the baseline
  const fc = (await apiAs("", "/market/forecast?crop=Onion&market=Kolar")).json;
  expect(fc.used === "model").toBe(fc.metrics.model_mae < fc.metrics.naive_mae);
  expect(fc.label).toBe("Forecast");
});
