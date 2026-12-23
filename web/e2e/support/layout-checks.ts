// What "broken" means for a screen, as rules a machine can check at any width (plan 009 D9.3). Each rule has a page of its
// own in ui/layout-checks.spec.ts that breaks exactly that rule, so a rule that finds nothing is noticed.
import type { Page } from "@playwright/test";

export type Rule = "page-overflow" | "outside" | "cut-text" | "cut-name" | "clipped" | "overlap" | "covered" | "no-size" | "raw-value";
export type LayoutProblem = { rule: Rule; selector: string; detail: string };

/** Everything the rules find on the page as it is now. Runs inside the page, so it must not use anything from outside. */
export function layoutProblems(page: Page): Promise<LayoutProblem[]> {
  return page.evaluate(() => {
    const found: { rule: Rule; selector: string; detail: string }[] = [];
    const root = document.documentElement;
    const width = root.clientWidth;
    const styleOf = (el: Element) => getComputedStyle(el);
    const name = (el: Element) => {
      const own = (e: Element) => e.tagName.toLowerCase() + (e.id ? `#${e.id}` : "")
        + [...e.classList].filter((c) => !c.includes(":")).slice(0, 2).map((c) => `.${c}`).join("");
      return el.parentElement && el !== document.body ? `${own(el.parentElement)} > ${own(el)}` : own(el);
    };
    const say = (rule: Rule, el: Element, detail: string) => {
      const selector = name(el);
      if (!found.some((f) => f.rule === rule && f.selector === selector)) found.push({ rule, selector, detail });
    };
    // 1 px boxes hold text for screen readers only (.sr, .wm-sr).
    const shown = (el: Element) => {
      const box = el.getBoundingClientRect();
      const style = styleOf(el);
      return box.width > 1 && box.height > 1 && style.visibility !== "hidden" && style.opacity !== "0" && !el.closest("[aria-hidden=true], .sr-only");
    };
    const ancestors = function* (el: Element) { for (let p = el.parentElement; p; p = p.parentElement) yield p; };
    const elements = [...document.body.querySelectorAll("*")].filter((el) => !el.closest("svg") || el.tagName === "svg");

    if (root.scrollWidth > width + 1) say("page-overflow", document.body, `the page is ${root.scrollWidth} px wide in a window of ${width} px`);

    for (const el of elements) {
      if (!shown(el)) continue;
      const box = el.getBoundingClientRect();
      if (box.right > width + 1 && ![...ancestors(el)].some((a) => a !== root && a !== document.body && /auto|scroll|hidden|clip/.test(styleOf(a).overflowX))) {
        say("outside", el, `ends at ${Math.round(box.right)} px in a window of ${width} px`);
      }
      const text = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent ?? "").join("").trim();
      const style = styleOf(el);
      if (text && el.scrollWidth > el.clientWidth + 1 && /hidden|clip/.test(style.overflowX) && style.textOverflow !== "ellipsis"
        && !el.closest("[title]")) {
        say("cut-text", el, `"${text.slice(0, 40)}" needs ${el.scrollWidth} px and has ${el.clientWidth} px`);
      }
      // "…" says that more follows: a title on the text, in it or around it must hold the text itself (a fixed word before it may be missing), not another text.
      const cut = (el.textContent ?? "").trim();
      if (cut && el.scrollWidth > el.clientWidth + 1 && /hidden|clip/.test(style.overflowX) && style.textOverflow === "ellipsis"
        && ![el, ...ancestors(el), ...el.querySelectorAll("[title]")].some((t) => {
          const title = t.getAttribute("title")?.trim();
          return title && (title.includes(cut.slice(0, 12)) || cut.endsWith(title));
        })) {
        say("cut-name", el, `"${cut.slice(0, 40)}" is cut and no title holds it`);
      }
    }

    // A box that hides what sticks out cannot be scrolled by a person: a control, a text or a table in it is lost.
    for (const el of elements) {
      const own = [...el.childNodes].some((n) => n.nodeType === Node.TEXT_NODE && n.textContent?.trim());
      if (!shown(el) || !(own || el.matches("button, a[href], input, select, textarea, table"))) continue;
      const right = el.getBoundingClientRect().right;
      for (const box of ancestors(el)) {
        const style = styleOf(box);
        if (style.textOverflow === "ellipsis" || /auto|scroll/.test(style.overflowX)) break;
        const edge = box.getBoundingClientRect().right;
        const inPanel = box.matches(".panel") && el.matches("table"); // a panel draws a border: its table ends inside it
        if ((/hidden|clip/.test(style.overflowX) || inPanel) && right > edge + 1) {
          say("clipped", el, `"${(el.textContent ?? "").trim().slice(0, 40)}" ends ${Math.round(right - edge)} px behind the edge of ${name(box)}`);
          break;
        }
      }
    }

    // The end of a text must be the thing one sees there, not a neighbour that is painted over it (page at rest, unscrolled).
    for (const el of elements) {
      const own = [...el.childNodes].some((n) => n.nodeType === Node.TEXT_NODE && n.textContent?.trim());
      const box = el.getBoundingClientRect();
      const [x, y] = [box.right - 3, box.top + box.height / 2];
      if (!own || !shown(el) || el.getClientRects().length > 1 || x > width || y < 0 || y > innerHeight) continue;
      if ([...ancestors(el)].some((a) => /auto|scroll|hidden|clip/.test(`${styleOf(a).overflowX} ${styleOf(a).overflowY}`) && a !== document.body
        && (a.getBoundingClientRect().right < x || a.getBoundingClientRect().bottom < y || a.getBoundingClientRect().top > y))) continue;
      const top = document.elementFromPoint(x, y);
      // Pages scroll under bars that stay (header, status bar), and a dialog covers its page on purpose.
      const stays = top && [top, ...ancestors(top)].some((a) => /sticky|fixed/.test(styleOf(a).position) && !a.contains(el));
      if (top && !stays && !el.contains(top) && !top.contains(el)) {
        say("overlap", el, `"${(el.textContent ?? "").trim().slice(0, 40)}" ends under ${name(top)}`);
      }
    }

    const raw = /\bundefined\b|\bNaN\b|\[object Object\]|Invalid Date/.exec(document.body.innerText);
    if (raw) say("raw-value", document.body, `the page shows "${raw[0]}"`);

    const rest = [root, ...elements].map((el) => [el, el.scrollLeft, el.scrollTop] as const);
    for (const el of document.querySelectorAll<HTMLElement>("button, a[href], input, select, textarea")) {
      const style = styleOf(el);
      if (el.closest("[aria-hidden=true], .sr-only, [inert]") || style.visibility === "hidden" || el.getClientRects().length === 0) continue;
      if (el instanceof HTMLInputElement && (el.type === "hidden" || style.opacity === "0")) continue; // drawn by its label
      const box = el.getBoundingClientRect();
      if (box.width < 8 || box.height < 8) {
        say("no-size", el, `${Math.round(box.width)} × ${Math.round(box.height)} px`);
        continue;
      }
      if (el.matches(":disabled")) continue;
      if (box.right <= 0) continue; // the closed menu of narrow screens waits left of the window
      el.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
      const now = el.getClientRects()[0] ?? el.getBoundingClientRect(); // the first line of a link that wraps
      const top = document.elementFromPoint(now.left + now.width / 2, now.top + now.height / 2);
      if (!top || !(top === el || el.contains(top) || top.contains(el) || (el.id && top.closest("label")?.getAttribute("for") === el.id))) {
        say("covered", el, `"${(el.getAttribute("aria-label") ?? el.innerText).slice(0, 40)}" is under ${top ? name(top) : "nothing: it lies outside the window"}`);
      }
    }
    // The next width is checked on a page at rest too: what was scrolled to reach a control goes back.
    for (const [el, left, top] of rest) el.scrollTo({ left, top, behavior: "instant" });
    return found;
    // The type is repeated for the code that runs in the page.
    type Rule = "page-overflow" | "outside" | "cut-text" | "cut-name" | "clipped" | "overlap" | "covered" | "no-size" | "raw-value";
  });
}
