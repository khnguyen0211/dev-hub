// Browser e2e (AC-3): walks the S11 pages on a running stack that scripts/e2e.py has filled with data.
// Needs DEVHUB_E2E_URL, DEVHUB_E2E_EMAIL and DEVHUB_E2E_PASSWORD; scripts/e2e.py sets them.
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  testIgnore: "**/ui/**", // fixed data, four workers: playwright.ui.config.ts
  outputDir: "test-output/playwright-results",
  reporter: [["list"]],
  timeout: 60_000,
  fullyParallel: false,
  workers: 1, // S11 reads the data S13 changes (invitations, projects): one spec at a time, in file order
  use: {
    baseURL: process.env.DEVHUB_E2E_URL ?? "http://localhost:8080",
    viewport: { width: 1440, height: 900 },
    trace: "off", // a trace would keep the typed owner password and the session cookie on disk
  },
  projects: [
    { name: "light", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 }, colorScheme: "light" } },
    { name: "dark", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 }, colorScheme: "dark" } },
  ],
});
