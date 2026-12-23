// How the words of the landing page break into lines, from a small phone to a wide screen (owner, 2026-12-23): no lone last word, no lopsided
// heading, no cut word, nothing outside the window or its box. A text that fails is shortened, or its box gets another width; never a <br>.
import { expect, test } from "@playwright/test";

const PATH = process.env.DEVHUB_LANDING_PATH ?? "/";
const SIZES = [
  [360, 740], [375, 667], [390, 844], [412, 915], [430, 932], [480, 900], [600, 960], [768, 1024], [820, 1180], [861, 900], [912, 1368], [1024, 768],
  [1180, 820], [1280, 720], [1366, 768], [1440, 900], [1522, 698], [1680, 1050], [1920, 950], [2560, 1300],
] as const;

test.use({ colorScheme: "light" }); // the page is dark whatever the visitor's system says

/** Runs in the page: what is wrong with the lines of its texts, as sentences. */
function wrongLines(): string[] {
  const wrong: string[] = [];
  for (const el of document.querySelectorAll<HTMLElement>("h1, h2, h3, main p, .thanks p, .foot p, dt, dd, .hours li")) {
    if (el.closest("[aria-hidden=true]") || el.matches(".at") || getComputedStyle(el).display === "none") continue;
    const lines: { middle: number; left: number; right: number; words: string[] }[] = [];
    const nodes = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
      for (const word of (node as Text).data.matchAll(/[^ \n\t]+/g)) {
        const range = document.createRange();
        range.setStart(node, word.index);
        range.setEnd(node, word.index + word[0].length);
        const boxes = [...range.getClientRects()], box = boxes[0], last = lines.at(-1);
        if (!box) continue;
        if (boxes.length > 1) wrong.push(`cut word: ${word[0]}`);
        const middle = box.top + box.height / 2;
        if (last && Math.abs(last.middle - middle) < box.height / 2) { last.words.push(word[0]); last.right = Math.max(last.right, box.right); }
        else lines.push({ middle, left: box.left, right: box.right, words: [word[0]] });
      }
    }
    if (!lines.length) continue;
    const widths = lines.map((l) => l.right - l.left), widest = Math.max(...widths), right = Math.max(...lines.map((l) => l.right));
    const text = lines.map((l) => l.words.join(" ")), say = (what: string) => wrong.push(`${what}: ${text.join(" / ")}`);
    const large = el.matches("h1, h2, h3, .quote, .two p");
    if (large && Math.min(...widths) < widest / 2) say("lopsided");
    if (!large && lines.length > 1 && (widths.at(-1)! < widest * 0.28 || (lines.at(-1)!.words.length === 1 && widths.at(-1)! < widest / 2))) say("lone last word");
    if (el.matches("h1, h2") && lines.length > (innerWidth > 860 ? 3 : 4)) say("too many lines");
    if (!large && Math.max(...text.map((t) => t.length)) > 78) say("line too long to read");
    const box = el.closest(".sheet, .kept, article, .thanks");
    if (right > innerWidth - 8 || (box && right > box.getBoundingClientRect().right - 6)) say("sticks out");
  }
  if (document.documentElement.scrollWidth > innerWidth) wrong.push("the page scrolls sideways");
  return wrong;
}

test("the text breaks into even lines at every size", async ({ page }) => {
  await page.goto(PATH);
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => document.getElementById("thanks")!.showPopover());
  for (const [width, height] of SIZES) {
    await page.setViewportSize({ width, height });
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    expect.soft(await page.evaluate(wrongLines), `${width}x${height}`).toEqual([]);
  }
});
