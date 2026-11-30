import { defineConfig } from "@playwright/test";

// Separate config: README screenshots only (never part of the test suite). Run:  npx playwright test -c playwright.screens.config.ts
export default defineConfig({
  testDir: "./tools",
  timeout: 180_000,
  workers: 1,
  reporter: "line",
  use: { actionTimeout: 15_000, baseURL: "http://localhost:3000", channel: "chrome" },
});
