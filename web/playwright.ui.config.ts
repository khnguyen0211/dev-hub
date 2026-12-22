// UI checks on fixed data (plan 009 D9.3): layout rules at four widths, and pictures on request. The API is answered by the
// test, so any server that serves the built web will do: DEVHUB_E2E_URL (scripts/e2e.py: Caddy with the real CSP).
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "e2e/ui",
  outputDir: "../test-output/ui",
  snapshotPathTemplate: "../test-output/ui-baseline/{arg}{ext}",
  reporter: [["list"]],
  timeout: 60_000,
  fullyParallel: true,
  workers: 4,
  use: {
    ...devices["Desktop Chrome"],
    baseURL: process.env.DEVHUB_E2E_URL ?? "http://localhost:8080",
    timezoneId: "Asia/Ho_Chi_Minh",
    locale: "en-US",
    screenshot: "only-on-failure",
    trace: "off",
  },
});
