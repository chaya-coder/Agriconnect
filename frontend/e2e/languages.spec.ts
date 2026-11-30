import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { apiAs, resetDb, sessionFor } from "./helpers";

// E7 — every one of the 22 scheduled languages + English can be selected and renders without broken layout.
// Languages with no machine-translation model (brx, doi, kok) must show the honest English-fallback banner instead of pretending.
const LOC = path.resolve(__dirname, "../src/locales");
// partial: translation still incomplete (Ol Chiki output is very slow on CPU) -> must show the honest "Only N% translated" banner
const PARTIAL = new Set(["sat"]);
const LANGS: Record<string, { rtl?: boolean; script: string; mt: boolean }> = {
  en: { script: "Latin", mt: true }, as: { script: "Bengali", mt: true }, bn: { script: "Bengali", mt: true }, brx: { script: "Devanagari", mt: false },
  doi: { script: "Devanagari", mt: false }, gu: { script: "Gujarati", mt: true }, hi: { script: "Devanagari", mt: true }, kn: { script: "Kannada", mt: true },
  ks: { rtl: true, script: "Perso-Arabic", mt: true }, kok: { script: "Devanagari", mt: false }, mai: { script: "Devanagari", mt: true }, ml: { script: "Malayalam", mt: true },
  mni: { script: "Meitei Mayek", mt: true }, mr: { script: "Devanagari", mt: true }, ne: { script: "Devanagari", mt: true }, or: { script: "Odia", mt: true },
  pa: { script: "Gurmukhi", mt: true }, sa: { script: "Devanagari", mt: true }, sat: { script: "Ol Chiki", mt: true }, sd: { rtl: true, script: "Perso-Arabic", mt: true },
  ta: { script: "Tamil", mt: true }, te: { script: "Telugu", mt: true }, ur: { rtl: true, script: "Perso-Arabic", mt: true },
};

test("E7 locale files: complete, placeholders intact", () => {
  const src: string[] = JSON.parse(fs.readFileSync(path.join(LOC, "_source.json"), "utf-8"));
  const ph = (s: string) => (s.match(/\{[a-zA-Z_]+\}/g) ?? []).sort().join(",");
  const report: Record<string, { translated: number; missing: number; broken: number }> = {};
  for (const [code, meta] of Object.entries(LANGS)) {
    if (code === "en") continue;
    const d: Record<string, string> = JSON.parse(fs.readFileSync(path.join(LOC, `${code}.json`), "utf-8"));
    const broken = Object.entries(d).filter(([k, v]) => ph(k) !== ph(v)).length;
    const missing = src.filter((k) => !(k in d)).length;
    report[code] = { translated: Object.keys(d).length, missing, broken };
    expect(broken, `${code}: placeholders must be preserved`).toBe(0);
    if (PARTIAL.has(code)) expect(Object.keys(d).length, `${code}: partial translation present`).toBeGreaterThan(0);
    else if (meta.mt) expect(missing / src.length, `${code}: at least 95% of strings translated`).toBeLessThan(0.05);
    else expect(Object.keys(d).length, `${code}: no MT model -> honest English fallback`).toBe(0);
  }
  fs.mkdirSync(path.resolve(__dirname, "../e2e-report"), { recursive: true });
  fs.writeFileSync(path.resolve(__dirname, "../e2e-report/locale-coverage.json"), JSON.stringify(report, null, 1));
});

test.describe("E7 languages in the browser", () => {
  test.beforeEach(async () => { await resetDb(); });
  for (const [code, meta] of Object.entries(LANGS)) {
    test(`E7 ${code} (${meta.script}${meta.rtl ? ", RTL" : ""})`, async ({ browser }) => {
      const o = await apiAs("", "/auth/otp/request", { phone: "9000000001" });
      const tok = (await apiAs("", "/auth/otp/verify", { phone: "9000000001", code: o.json.demo_code })).json.token;
      const s = await sessionFor(browser, tok, code);
      await s.page.setViewportSize({ width: 360, height: 740 });
      for (const route of ["/dashboard", "/market", "/store", "/listings/new", "/agent", "/rewards"]) {
        await s.page.goto(route);
        await s.page.waitForLoadState("networkidle");
        const html = s.page.locator("html");
        await expect(html).toHaveAttribute("lang", code);
        await expect(html).toHaveAttribute("dir", meta.rtl ? "rtl" : "ltr");
        await expect(html).toHaveAttribute("data-script", meta.script);
        // no broken layout: nothing wider than a 360px phone screen
        const overflow = await s.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        expect(overflow, `${code} ${route}: horizontal overflow`).toBeLessThanOrEqual(1);
        // all interactive controls remain visible & tappable text is present
        expect(await s.page.getByRole("link").count()).toBeGreaterThan(3);
      }
      await s.page.goto("/dashboard");
      await s.page.waitForLoadState("networkidle");
      if (!meta.mt) await expect(s.page.getByRole("status").filter({ hasText: /fallback/ }).first()).toBeVisible();   // honest, labelled Hindi fallback
      else if (PARTIAL.has(code)) await expect(s.page.getByText(/Only \d+% of the interface/)).toBeVisible();   // honest partial banner
      else if (code !== "en") await expect(s.page.getByText(/./).first()).toBeVisible();
      // the page text must actually be in the selected script (not English) for supported languages
      if (code !== "en" && meta.mt && !PARTIAL.has(code)) {
        const body = await s.page.locator("main").innerText();
        const sample = body.replace(/[A-Za-z0-9\s.,:;()₹/%+\-—·'"!?&|…#]/g, "");
        expect(sample.length, `${code}: expected native-script text on the dashboard`).toBeGreaterThan(5);
      }
      await s.page.screenshot({ path: `e2e-report/lang-${code}.png`, fullPage: false });
    });
  }
});
