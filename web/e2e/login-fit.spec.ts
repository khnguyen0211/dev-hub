// The sign-in page fits the screen: no scroll bar on common laptop and desktop viewports (owner, 2026-12-17:
// a 16" laptop showed one, a 27" screen did not). The stage sizes itself by height too and drops its
// decorative parts on short screens; the form is never cut. Needs no sign-in, only a running stack.
import { expect, test } from "@playwright/test";

const viewports = [
  [1280, 600], [1366, 657], [1440, 700], [1536, 700], [1600, 800], [1920, 870], [1920, 1080], [2560, 1300],
  [1024, 700], [768, 1000], [390, 700],
] as const;

test("the sign-in page fits every common viewport without scrolling", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  for (const lang of ["EN", "VI"]) {
    await page.locator(".login-side-top button", { hasText: new RegExp(`^${lang}$`) }).click();
    for (const [width, height] of viewports) {
      await page.setViewportSize({ width, height });
      const size = await page.evaluate(() => {
        const root = document.documentElement;
        return { scrollHeight: root.scrollHeight, scrollWidth: root.scrollWidth, height: innerHeight, width: innerWidth };
      });
      expect.soft(size.scrollHeight, `${lang} ${width}x${height} vertical`).toBeLessThanOrEqual(size.height);
      expect.soft(size.scrollWidth, `${lang} ${width}x${height} horizontal`).toBeLessThanOrEqual(size.width);
      await expect(page.locator(".login-card")).toBeInViewport({ ratio: 1 });
    }
  }
});
