// The layout rules find what they are for: one small page per rule that breaks exactly that rule, and one that is fine.
import { expect, test } from "@playwright/test";
import { layoutProblems, type Rule } from "../support/layout-checks";

const page = (body: string) => `<!doctype html><html><body style="margin:0">${body}</body></html>`;
const BROKEN: Record<Rule, string> = {
  "page-overflow": `<div style="overflow:visible;width:300px"><svg width="900" height="20" aria-hidden="true"></svg></div>`,
  outside: `<div style="overflow:hidden;width:100vw;position:fixed"></div><p style="position:fixed;left:700px;width:300px;margin:0">far right</p>`,
  "cut-text": `<p style="width:80px;overflow:hidden;white-space:nowrap">a sentence that does not fit</p>`,
  "cut-name": `<div title="a description"><p style="width:80px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">a name that does not fit</p></div>`,
  clipped: `<div style="overflow:hidden;width:200px"><div style="width:400px;text-align:right"><button>Download</button></div></div>`,
  overlap: `<div style="display:flex;width:300px"><div style="width:150px;white-space:nowrap"><span>a name that is longer than its pane</span></div><div style="position:relative;width:150px;height:40px;background:#fff"></div></div>`,
  covered: `<button style="width:90px;height:30px">Save</button><div style="position:fixed;inset:0;background:#fff">over it</div>`,
  "no-size": `<button style="width:2px;height:2px;padding:0;border:0"></button>`,
  "raw-value": `<p>Published by undefined</p>`,
};

for (const [rule, body] of Object.entries(BROKEN)) {
  test(`the rule ${rule} finds a page that breaks it`, async ({ page: tab }) => {
    await tab.setViewportSize({ width: 800, height: 600 });
    await tab.setContent(page(body));
    expect([...new Set((await layoutProblems(tab)).map((p) => p.rule))]).toEqual([rule]);
  });
}

test("a page that is fine has no problem", async ({ page: tab }) => {
  await tab.setViewportSize({ width: 800, height: 600 });
  await tab.setContent(page(`<div style="width:200px;overflow:auto"><p style="width:900px">a table that scrolls by itself</p></div>
    <p style="width:80px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="an ellipsis says that more follows">an ellipsis says that more follows</p>
    <p style="width:80px;overflow:hidden;white-space:nowrap" title="the whole text">the title holds the whole text</p>
    <label><input type="checkbox"> pick</label> <a href="#x">link</a> <button>Save</button><button disabled>Off</button>`));
  expect(await layoutProblems(tab)).toEqual([]);
});
