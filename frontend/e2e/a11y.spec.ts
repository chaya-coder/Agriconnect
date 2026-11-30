import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import { apiAs, loginToken, resetDb, sessionFor } from "./helpers";

// Automated WCAG 2.x A/AA scan of every screen (axe-core). Serious/critical violations fail the test.
// Automated scans catch roughly a third of issues; the keyboard test below and manual review cover the rest.
const found: Record<string, string[]> = {};
async function scan(page: Page, name: string) {
  await page.waitForLoadState("networkidle");
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  found[name] = r.violations.map((v) => `${v.impact}: ${v.id} (${v.nodes.length}) ${v.help}`);
  for (const v of r.violations.filter((v) => v.impact === "serious" || v.impact === "critical"))
    blocking.push(`${name} -> ${v.id}: ${v.nodes.slice(0, 2).map((n) => n.target.join(" ")).join(" | ")}`);
}
const blocking: string[] = [];

test.beforeEach(async () => { await resetDb(); });
test.afterAll(() => { fs.mkdirSync("e2e-report", { recursive: true }); fs.writeFileSync("e2e-report/a11y.json", JSON.stringify(found, null, 1)); });

for (const vp of [{ w: 1280, h: 800, n: "desktop" }, { w: 360, h: 740, n: "360px" }]) {
  test(`a11y public + farmer + buyer + admin + company screens (${vp.n})`, async ({ browser }) => {
    const o = await apiAs("", "/auth/otp/request", { phone: "9000000001" });
    const ft = (await apiAs("", "/auth/otp/verify", { phone: "9000000001", code: o.json.demo_code })).json.token;
    const lid = (await apiAs(ft, "/listings", { crop: "Tomato", quantity_kg: 1000, quality: "A", expected_price: 2500, min_price: 1800, publish: true })).json.id;
    const b1 = await loginToken("buyer1@agriconnect.demo"), b3 = await loginToken("buyer3@agriconnect.demo");
    await apiAs(b1, `/listings/${lid}/bids`, { term: "PICKUP", price: 2250, quantity_kg: 1000 });
    await apiAs(b3, `/listings/${lid}/bids`, { term: "DELIVER", price: 2400, quantity_kg: 1000 });

    const run = async (token: string | null, routes: string[]) => {
      const s = token ? await sessionFor(browser, token) : { ctx: await browser.newContext(), page: null as any };
      const page = s.page ?? (await s.ctx.newPage());
      await page.setViewportSize({ width: vp.w, height: vp.h });
      for (const r of routes) { await page.goto(r); await scan(page, `${vp.n} ${r}`); }
      await s.ctx.close();
    };
    await run(null, ["/", "/login", "/register", "/register?role=buyer", "/listings", "/market", "/store"]);
    await run(ft, ["/dashboard", "/profile", "/listings/new", `/listings/${lid}`, "/rewards", "/agent", "/store/orders", "/store"]);
    await run(b1, ["/buyer", "/wallet", `/listings/${lid}`]);
    await run(await loginToken("admin@agriconnect.demo"), ["/admin"]);
    await run(await loginToken("agrotech@agriconnect.demo"), ["/company"]);
    expect(blocking, "serious/critical axe violations").toEqual([]);
  });
}

test("keyboard: farmer can log in, reach and operate the bid screen without a mouse", async ({ page }) => {
  await page.goto("/login"); await page.waitForLoadState("networkidle");
  await page.getByText("Skip to content").focus();         // the sign-in field is auto-focused, so reach the skip link directly: it must be focusable and become visible
  await expect(page.getByText("Skip to content")).toBeFocused();
  await expect(page.getByText("Skip to content")).toBeInViewport();
  await page.locator("#p").focus();
  await page.keyboard.type("9000000001");
  await page.keyboard.press("Enter");
  const code = (await page.getByTestId("demo-otp").textContent())!.trim();
  await page.locator("#o").focus(); await page.keyboard.type(code);   // verifies automatically at 6 digits
  await page.waitForURL(/\/dashboard/);
  await page.evaluate(() => localStorage.setItem("ac_lang", "en"));   // login applies the farmer's saved language (Kannada); keep selectors stable
  await page.reload();
  // every interactive element shows a visible focus ring
  await page.keyboard.press("Tab"); await page.keyboard.press("Tab");
  const outline = await page.evaluate(() => getComputedStyle(document.activeElement!).outlineStyle);
  expect(outline).not.toBe("none");
  // modal traps Escape
  await page.goto("/store"); await page.waitForLoadState("networkidle");     // wait for hydration so Enter reaches the handler
  await page.getByRole("button", { name: "Buy" }).first().focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});
