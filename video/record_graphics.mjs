// Records each animated graphic scene (HTML) to a 1280x720 webm of the narration length. Run from frontend/:  node ../video/record_graphics.mjs [sceneId ...] [--shots]
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { createRequire } from "node:module";
const { chromium } = createRequire(path.resolve("package.json"))("@playwright/test");

const ROOT = path.resolve("../video");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "out/durations.json"), "utf8"));
const args = process.argv.slice(2);
const shots = args.includes("--shots");
const only = args.filter((a) => !a.startsWith("--"));
const ids = Object.keys(D).filter((k) => k.startsWith("s") && (only.length === 0 || only.includes(k)));
const clips = path.join(ROOT, "out/clips");
fs.mkdirSync(clips, { recursive: true });

const browser = await chromium.launch({ channel: "chrome" });
for (const id of ids) {
  const url = pathToFileURL(path.join(ROOT, "graphics", id + ".html")).href;
  if (shots) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
    const p = await ctx.newPage(); await p.goto(url); await p.waitForTimeout(1500); await p.evaluate(() => document.getAnimations().forEach((a) => { try { a.finish(); } catch {} })); await p.waitForTimeout(2500);
    await p.screenshot({ path: path.join(ROOT, "out", id + ".png") }); await ctx.close(); continue;
  }
  const tmp = path.join(ROOT, "out", "tmp_" + id); fs.rmSync(tmp, { recursive: true, force: true });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: tmp, size: { width: 1280, height: 720 } } });
  const p = await ctx.newPage(); await p.goto(url);
  await p.waitForTimeout((D[id] + 1.0) * 1000);
  await ctx.close();
  const f = fs.readdirSync(tmp).find((x) => x.endsWith(".webm"));
  fs.copyFileSync(path.join(tmp, f), path.join(clips, id + ".webm")); fs.rmSync(tmp, { recursive: true, force: true });
  console.log("recorded", id, D[id] + "s");
}
await browser.close();
