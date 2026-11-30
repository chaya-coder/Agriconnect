// Renders an HTML file to a PDF with Chrome (Playwright, system Chrome: no browser download). Run from frontend/:
//   node ../scripts/study/html_to_pdf.mjs <in.html> <out.pdf> "<running header text>"
import path from "node:path";
import { pathToFileURL } from "node:url";
import { createRequire } from "node:module";
const { chromium } = createRequire(path.resolve("package.json"))("@playwright/test");
const [, , input, output, header = "AgriConnect AI"] = process.argv;
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
await page.goto(pathToFileURL(path.resolve(input)).href, { waitUntil: "load" });
await page.pdf({
  path: path.resolve(output), format: "A4", printBackground: true, displayHeaderFooter: true,
  margin: { top: "18mm", bottom: "20mm", left: "16mm", right: "16mm" },
  headerTemplate: `<div style="font-size:8px;color:#8a9a90;width:100%;padding:0 16mm;font-family:Segoe UI,Arial;display:flex;justify-content:space-between"><span>${header}</span><span>AgriConnect AI</span></div>`,
  footerTemplate: `<div style="font-size:8px;color:#8a9a90;width:100%;padding:0 16mm;font-family:Segoe UI,Arial;display:flex;justify-content:space-between"><span>github.com/chaya-coder/Agriconnect</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`,
});
await browser.close();
console.log("pdf written", output);
