import { defineConfig } from "@playwright/test";

// Real frontend + backend + PostgreSQL. Uses the installed Chrome (no browser download). Servers must already be running:
//   backend:  ALLOW_DEV_RESET=1 uvicorn app.main:app --port 8000
//   frontend: npm run dev   (or build + start)
export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  expect: { timeout: 10_000 },
  workers: 1,               // tests share one database and reset it
  retries: 0,               // no retries: flaky tests must be fixed, not hidden
  reporter: [["list"], ["html", { outputFolder: "e2e-report", open: "never" }]],
  use: { actionTimeout: 10_000, navigationTimeout: 30_000, baseURL: "http://localhost:3000", channel: "chrome", trace: "retain-on-failure", screenshot: "only-on-failure" },
});
