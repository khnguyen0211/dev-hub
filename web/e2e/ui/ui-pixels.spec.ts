// Pictures of every page, compared pixel by pixel with the last accepted ones (plan 009 D9.3). Only on a developer's PC, with
// DEVHUB_UI_BASELINE=1: fonts are drawn differently per machine, so the pictures (test-output/ui-baseline/) are not in git.
// A change on purpose: look at each difference, then `-- --update-snapshots`.
import { expect, test } from "@playwright/test";
import { openCase, UI_CASES } from "../support/ui-pages";

test.skip(process.env.DEVHUB_UI_BASELINE !== "1", "set DEVHUB_UI_BASELINE=1 to compare with this machine's pictures");

for (const ui of UI_CASES.filter((c) => c.state === "normal" || c.state === "long")) {
  for (const [lang, theme] of [["en", "light"], ["vi", "dark"]] as const) {
    for (const width of [390, 1280]) {
      test(`${ui.page}, ${ui.state}, ${lang}, ${theme}, ${width}`, async ({ page }) => {
        await page.setViewportSize({ width, height: 800 });
        await openCase(page, ui, { lang, theme });
        await expect(page).toHaveScreenshot(`${ui.page}-${ui.state}-${lang}-${theme}-${width}.png`, { maxDiffPixels: 0, animations: "disabled", caret: "hide" });
      });
    }
  }
}
