import { expect, type Browser, type BrowserContext, type Page, request } from "@playwright/test";

export const API = "http://localhost:8000/api";
export const PASSWORD = "Demo@1234";

export async function resetDb() {
  const ctx = await request.newContext();
  const r = await ctx.post(`${API}/dev/reset`, { timeout: 60_000, headers: { "X-AgriConnect-Dev": "1" } });   // reseeding ~5k market rows can take >10s on a busy machine
  expect(r.ok(), "dev reset (start backend with ALLOW_DEV_RESET=1)").toBeTruthy();
  await ctx.dispose();
}

/** Real API login; returns a JWT. Used to open an independent browser session per user. */
export async function loginToken(email: string, password = PASSWORD): Promise<string> {
  const ctx = await request.newContext();
  const r = await ctx.post(`${API}/auth/login`, { data: { email, password } });
  expect(r.ok()).toBeTruthy();
  const j = await r.json();
  await ctx.dispose();
  return j.token;
}

export async function apiAs(token: string, path: string, body?: unknown, method?: string) {
  const ctx = await request.newContext({ extraHTTPHeaders: { Authorization: `Bearer ${token}`, "X-AgriConnect-Dev": "1" } });
  const r = await ctx.fetch(`${API}${path}`, { method: method ?? (body !== undefined ? "POST" : "GET"), data: body });
  const out = { status: r.status(), json: await r.json().catch(() => null) };
  await ctx.dispose();
  return out;
}

/** A separate browser context (own storage) already signed in as the given token. English UI forced for stable selectors. */
export async function sessionFor(browser: Browser, token: string, lang = "en"): Promise<{ ctx: BrowserContext; page: Page }> {
  const ctx = await browser.newContext();
  await ctx.addInitScript(([t, l]) => { localStorage.setItem("ac_token", t); localStorage.setItem("ac_lang", l); }, [token, lang]);
  return { ctx, page: await ctx.newPage() };
}

export async function farmerViaOtp(browser: Browser, phone: string, _name = "") {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/register");
  await page.locator("#lang").selectOption("kn");                 // language is chosen on the same screen
  await page.locator("#p").fill(phone);
  await page.locator("#p").press("Enter");                         // Get OTP
  const code = (await page.getByTestId("demo-otp").textContent())!.trim();
  await page.locator("#o").fill(code);                             // auto-verifies at 6 digits
  await page.waitForURL(/\/dashboard/);
  return { ctx, page };
}
