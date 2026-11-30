import { expect, test } from "@playwright/test";
import { apiAs, resetDb, loginToken } from "./helpers";

// OTP in the browser: one screen for sign-in and sign-up. The provider is simulated (the code is shown on screen).
test.beforeEach(async () => { await resetDb(); });

const open = async (browser: any, lang = "en", vp = { width: 1280, height: 800 }) => {
  const ctx = await browser.newContext({ viewport: vp });
  await ctx.addInitScript((l: string) => localStorage.setItem("ac_lang", l), lang);
  return { ctx, page: await ctx.newPage() };
};

test("new farmer: mobile -> Get OTP -> Fill code -> account created free, language kept", async ({ browser }) => {
  const { ctx, page } = await open(browser);
  await page.goto("/register");
  await expect(page.getByRole("heading", { name: "Sign in with your mobile number" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Get OTP" })).toBeDisabled();                  // nothing to send yet
  await page.locator("#p").fill("98765 43210");                                                  // formatting is forgiven
  await expect(page.locator("#p")).toHaveValue("9876543210");
  await page.getByRole("button", { name: "Get OTP" }).click();
  await expect(page.getByText("Simulated OTP — no SMS is sent")).toBeVisible();                // honest label
  await page.locator("#lang").selectOption("ta");                                                // language is chosen on the same screen (UI switches at once)
  await page.getByTestId("fill-otp").click();                                                   // one tap: fills AND signs in
  await page.waitForURL(/\/dashboard\?welcome=1/);
  const token = await page.evaluate(() => localStorage.getItem("ac_token"));
  const me = (await apiAs(token!, "/me")).json;
  expect(me.phone).toBe("9876543210"); expect(me.language).toBe("ta"); expect(me.role).toBe("farmer");
  await ctx.close();
});

test("an existing farmer signs in by typing the code (auto-submits at the 6th digit, no welcome banner)", async ({ browser }) => {
  const { ctx, page } = await open(browser); await page.goto("/login");
  await page.locator("#p").fill("9000000001"); await page.locator("#p").press("Enter");       // the seeded demo farmer
  const code = (await page.getByTestId("demo-otp").textContent())!.trim();
  await page.locator("#o").pressSequentially(code);
  await page.waitForURL(/\/dashboard$/);                                                        // existing user: no ?welcome
  await ctx.close();
});

test("wrong code shows tries left and clears the box; a pasted code with spaces then works", async ({ browser }) => {
  const { ctx, page } = await open(browser); await page.goto("/register");
  await page.locator("#p").fill("9876543210"); await page.locator("#p").press("Enter");
  const code = (await page.getByTestId("demo-otp").textContent())!.trim();
  const wrong = code === "000000" ? "111111" : "000000";
  await page.locator("#o").fill(wrong);
  await expect(page.getByText("Wrong code. 4 tries left.")).toBeVisible();
  await expect(page.locator("#o")).toHaveValue("");
  await page.locator("#o").fill(wrong);
  await expect(page.getByText("Wrong code. 3 tries left.")).toBeVisible();
  await page.locator("#o").evaluate((el: HTMLElement, v: string) => {
    const dt = new DataTransfer(); dt.setData("text", v);
    el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
  }, `${code.slice(0, 3)} ${code.slice(3)}`);
  await page.waitForURL(/dashboard/);
  await ctx.close();
});

test("five wrong tries lock the code; a new code is offered and works; resend countdown is shown", async ({ browser }) => {
  const { ctx, page } = await open(browser); await page.goto("/register");
  await page.locator("#p").fill("9876543210"); await page.locator("#p").press("Enter");
  const code = (await page.getByTestId("demo-otp").textContent())!.trim();
  const wrong = code === "000000" ? "111111" : "000000";
  await expect(page.getByText(/Get a new code in \d+s/)).toBeVisible();                        // resend cooldown counts down
  for (let i = 0; i < 5; i++) { await page.locator("#o").fill(wrong); await expect(page.getByText(/Wrong code/)).toBeVisible(); }
  await page.locator("#o").fill(code);
  await expect(page.getByText("Too many wrong tries. Tap “Get a new code”.")).toBeVisible();   // right code, but locked
  const again = page.getByRole("button", { name: "Get a new code" });
  await again.waitFor({ timeout: 30_000 });                                                     // appears when the cooldown ends
  await again.click();
  const fresh = (await page.getByTestId("demo-otp").textContent())!.trim();
  await page.locator("#o").fill(fresh);
  await page.waitForURL(/dashboard/);
  await ctx.close();
});

test("invalid numbers are explained; a buyer's number is sent to email login; change number works", async ({ browser }) => {
  const { ctx, page } = await open(browser); await page.goto("/register");
  await page.locator("#p").fill("5876543210");
  await expect(page.getByText("A mobile number starts with 6, 7, 8 or 9")).toBeVisible();
  await expect(page.getByRole("button", { name: "Get OTP" })).toBeDisabled();
  await apiAs("", "/auth/buyer/register", { name: "Phone Buyer", email: "phonebuyer@example.com", password: "StrongPass1", buyer_type: "retailer", phone: "9123456780" });   // a buyer who has a mobile number
  await page.locator("#p").fill("9123456780"); await page.locator("#p").press("Enter");
  await page.getByTestId("fill-otp").click();
  await expect(page.getByText(/belongs to a buyer account/)).toBeVisible();
  await expect(page.getByRole("link", { name: "Go to buyer login" })).toBeVisible();
  await page.getByRole("button", { name: "Change number" }).click();
  await expect(page.getByRole("button", { name: "Get OTP" })).toBeVisible();
  await ctx.close();
});

test("360px phone: the whole OTP flow fits and is reachable by keyboard", async ({ browser }) => {
  const { ctx, page } = await open(browser, "en", { width: 360, height: 740 });
  await page.goto("/register");
  await page.locator("#p").fill("9876543210"); await page.keyboard.press("Enter");
  await expect(page.getByTestId("demo-otp")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  await expect(page.locator("#o")).toBeFocused();                                                // focus moves to the code box by itself
  await page.keyboard.press("Shift+Tab");                                                        // keyboard path back to the "Fill code" button
  await expect(page.getByTestId("fill-otp")).toBeFocused();
  await page.keyboard.press("Enter");
  await page.waitForURL(/dashboard/);
  await ctx.close();
});
