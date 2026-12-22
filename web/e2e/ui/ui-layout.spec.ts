// No page is broken in any state, language or width (plan 009 D9.3): nothing sticks out, is cut, is covered or shows a raw
// value, and the console stays clean. Defects from before this check: support/known-defects.ts, a list that only shrinks.
import { expect, test } from "@playwright/test";
import { layoutProblems } from "../support/layout-checks";
import { KNOWN_DEFECTS } from "../support/known-defects";
import { openCase, UI_CASES } from "../support/ui-pages";

const WIDTHS = [390, 768, 1280, 1920];
for (const lang of ["en", "vi"] as const) {
  for (const ui of UI_CASES) {
    test(`${ui.page}, ${ui.state}, ${lang}`, async ({ page }) => {
      await page.setViewportSize({ width: 1280, height: 800 });
      const { unknown, errors } = await openCase(page, ui, { lang, theme: "light" });
      const known = (KNOWN_DEFECTS[`${ui.page}, ${ui.state}`] ?? [])
        .filter((key) => !key.endsWith(")") || key.endsWith(`(${lang})`)).map((key) => key.replace(/ \((en|vi)\)$/, ""));
      const seen = new Set<string>();
      const problems: string[] = [];
      for (const width of WIDTHS) {
        await page.setViewportSize({ width, height: 800 });
        await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
        await page.waitForTimeout(250); // panes slide to their new place (motion.css)
        for (const p of await layoutProblems(page)) {
          const key = `${p.rule}: ${p.selector}`;
          seen.add(key);
          if (!known.includes(key)) problems.push(`${width} px: ${key}: ${p.detail}`);
        }
      }
      expect.soft(problems, "layout").toEqual([]);
      expect.soft(known.filter((key) => !seen.has(key)), "known defects that are gone: remove them from KNOWN_DEFECTS").toEqual([]);
      expect.soft(unknown, "requests without a fixture").toEqual([]);
      expect.soft(errors, "console").toEqual([]);
    });
  }
}
