// The landing page in a browser (plan 011 D9), on "/" of the proxy with DEVHUB_LANDING=on. Another server: DEVHUB_LANDING_PATH=/landing.html.
import { gzipSync } from "node:zlib";
import { expect, test, type Page } from "@playwright/test";
import { layoutProblems } from "../support/layout-checks";

const PATH = process.env.DEVHUB_LANDING_PATH ?? "/";
const SECTIONS = ["why", "day", "then", "who", "own", "contact"];
test.use({ colorScheme: "light" }); // the page is dark whatever the visitor's system says

/** Without `pictures` the canvases have no WebGL: the layout is the same, and a machine without a graphics card is not kept busy drawing. */
async function open(page: Page, pictures = false): Promise<string[]> {
  if (!pictures) await page.addInitScript(() => { HTMLCanvasElement.prototype.getContext = () => null; });
  const said: string[] = [];
  page.on("console", (m) => {
    const picture = m.text().includes("GPU stall due to ReadPixels"); // the browser on the test's own screenshots, without a graphics card
    if ((m.type() === "error" || m.type() === "warning") && !picture) said.push(m.text().slice(0, 300));
  });
  page.on("pageerror", (e) => said.push(e.message));
  await page.goto(PATH);
  await expect(page).toHaveTitle(/^DevHub: /);
  return said;
}

/** Texts and buttons that a reader cannot see where they are; the clock's own frame is a picture. */
const unseen = (page: Page) => page.evaluate(() => [...document.querySelectorAll("main h1, main h2, main h3, main p, main dt, main dd, main li, main button, .nav button")]
  .filter((el) => !el.closest("[aria-hidden=true]") && !el.matches(".at"))
  .filter((el) => { let seen = 1; for (let e: Element | null = el; e; e = e.parentElement) seen *= Number(getComputedStyle(e).opacity); return seen < 0.95 || getComputedStyle(el).visibility === "hidden" || !el.getClientRects().length; })
  .map((el) => (el.textContent ?? "").trim().slice(0, 40)));

for (const [width, height] of [[360, 640], [390, 844], [768, 1024], [1440, 900], [1522, 698], [1920, 1080]] as const) {
  test(`fits ${width}x${height}, and the console stays clean`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    const said = await open(page);
    for (const id of SECTIONS) {
      await page.evaluate((s) => document.getElementById(s)!.scrollIntoView(), id);
      await page.waitForTimeout(400);
    }
    await page.evaluate(() => scrollTo(0, 0));
    await expect(page.locator(".hours li").last()).toHaveCSS("opacity", "1", { timeout: 20_000 });
    expect((await layoutProblems(page)).filter((p) => !p.selector.endsWith("a.skip"))).toEqual([]); // it waits above the window for the Tab key
    expect(await page.locator("button.contact, a.lockup").evaluateAll((all) => all.filter((el) => el.getClientRects().length && el.getBoundingClientRect().height < 44).map((el) => el.outerHTML))).toEqual([]);
    expect(said).toEqual([]);
  });
}

test("Contact says thank you, by mouse and by keyboard", async ({ page }) => {
  await open(page);
  const thanks = page.getByRole("dialog", { name: "Thank you for your interest" });
  await expect(thanks).toBeHidden();
  await page.locator(".hero .contact").click();
  await expect(thanks).toBeVisible();
  await expect(thanks.getByRole("button", { name: "Close" })).toBeFocused();
  for (const key of ["Tab", "Shift+Tab"]) { // around its two controls, never to a button behind the backdrop
    await page.keyboard.press(key);
    await expect(thanks.getByRole("link", { name: "Login" })).toBeFocused();
    await page.keyboard.press(key);
    await expect(thanks.getByRole("button", { name: "Close" })).toBeFocused();
  }
  await page.keyboard.press("Escape");
  await expect(thanks).toBeHidden();
  await expect(page.locator(".hero .contact")).toBeFocused();
  await page.locator("#contact .contact").click();
  await thanks.getByRole("button", { name: "Close" }).click();
  await expect(thanks).toBeHidden();
  await page.locator(".nav .contact").click();
  await expect(thanks).toBeVisible();
  await page.mouse.click(5, 300); // beside it
  await expect(thanks).toBeHidden();
});

test("Login in the thank-you opens the sign-in page", async ({ page }) => {
  await open(page);
  await page.locator(".hero .contact").click();
  await page.locator("#thanks").getByRole("link", { name: "Login" }).click();
  await expect(page).toHaveURL(/\/login$/);
});

for (const reducedMotion of ["no-preference", "reduce"] as const) {
  test(`a reload starts again at the opening, Back returns to the place (motion: ${reducedMotion})`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion });
    await open(page);
    const top = () => page.evaluate(() => scrollY);
    const reloadFrom = async (id: string) => {
      await page.evaluate((s) => document.getElementById(s)!.scrollIntoView(), id);
      await expect.poll(top).toBeGreaterThan(1000);
      await page.waitForTimeout(300); // the browser notes the place a moment after the scroll
      await page.reload();
      await page.waitForTimeout(500); // and would go back to it after the load
      expect(await top()).toBe(0);
    };
    await reloadFrom("who");
    await reloadFrom("contact"); // a second one: the browser keeps the choice with the page's entry in the history
    await page.evaluate(() => document.getElementById("who")!.scrollIntoView());
    await page.waitForTimeout(300);
    await page.goto("/login");
    await page.goBack();
    await expect.poll(top).toBeGreaterThan(1000);
    await reloadFrom("contact");
  });
}

test("reads without motion", async ({ browser }) => {
  for (const options of [{ reducedMotion: "reduce" }, { javaScriptEnabled: false }] as const) {
    const context = await browser.newContext(options);
    const page = await context.newPage();
    const said = await open(page);
    if (!("javaScriptEnabled" in options)) expect(await unseen(page)).toEqual([]);
    for (const text of ["Contact", "Your agent finds the cause"]) await expect(page.getByText(text).last()).toBeVisible();
    await expect(page.locator(".hero .contact")).toHaveCSS("opacity", "1");
    await page.locator(".hero .contact").click();
    await expect(page.locator("#thanks")).toBeVisible();
    expect(said).toEqual([]);
    await context.close();
  }
});

test("prints what the reader has not scrolled to", async ({ page }) => {
  await open(page);
  expect((await unseen(page)).length).toBeGreaterThan(20);
  await page.emulateMedia({ media: "print" });
  expect(await unseen(page)).toEqual(["Contact"]); // the button of the bar, which shows only below the first screen
  await expect(page.locator(".was")).toHaveCSS("clip-path", "none");
  await expect(page.locator(".skip")).toBeHidden(); // fixed: it would stand on every sheet, over the text
});

test("reads when its scripts do not load", async ({ page }) => {
  await page.route("**/assets/*.js", (route) => route.abort());
  await open(page);
  await expect(page.locator(".hero .contact")).toBeVisible();
  await expect.poll(() => unseen(page), { timeout: 8_000 }).toEqual([]);
});

for (const [name, webgl] of [["there is no WebGL", false], ["the driver refuses a shader", true]] as const) {
  test(`reads when ${name}`, async ({ page }) => {
    if (webgl) await page.addInitScript(() => { WebGL2RenderingContext.prototype.getShaderParameter = () => false; });
    const said = await open(page, webgl);
    await expect(page.locator("canvas")).toHaveCount(0);
    await expect(page.locator(".pitch")).toHaveCSS("opacity", "1");
    await page.evaluate(() => document.getElementById("day")!.scrollIntoView());
    await expect(page.locator(".where")).toHaveText("On the development machine");
    expect(said).toEqual([]);
  });
}

test("a scene plays again when the reader comes back, and the mouse changes nothing", async ({ page }) => {
  // Every hour the clock of the opening shows, because a slow machine draws few of them; `starts` counts the falls back to the evening.
  await page.addInitScript(() => addEventListener("DOMContentLoaded", () => {
    const clock = document.querySelector<HTMLElement>(".hour")!;
    let before = "";
    new MutationObserver(() => {
      const now = clock.textContent ?? "";
      if (now >= "21:40" && !(before >= "21:40")) clock.dataset.starts = String(Number(clock.dataset.starts ?? 0) + 1);
      before = now;
    }).observe(clock, { childList: true, characterData: true, subtree: true });
  }));
  const said = await open(page, true);
  const clock = page.locator(".hour"), ring = page.locator(".ring canvas");
  await expect(clock).toHaveAttribute("data-starts", "1");
  await expect(clock).toHaveText("08:20", { timeout: 20_000 });
  await expect(page.locator(".hours li").last()).toHaveCSS("opacity", "1", { timeout: 20_000 });
  const rest = await page.screenshot();
  for (const x of [100, 700, 1100]) await page.mouse.move(x, 620);
  expect((await page.screenshot()).equals(rest)).toBe(true);
  await page.evaluate(() => document.getElementById("own")!.scrollIntoView());
  await expect(ring).toHaveCSS("visibility", "visible");
  await page.evaluate(() => scrollTo(0, 0));
  await expect(ring).toHaveCSS("visibility", "hidden");
  await expect(clock).toHaveAttribute("data-starts", "2");
  expect(said).toEqual([]);
});

test("the clock turns to the entry being read", async ({ page }) => {
  await open(page);
  await page.locator(".entries li").nth(2).scrollIntoViewIfNeeded();
  await page.locator(".entries li").nth(2).evaluate((el) => el.scrollIntoView({ block: "center" }));
  await expect(page.locator(".where")).toHaveText("On the test machine");
  await expect.poll(() => page.locator(".dg > span:first-child").allTextContents(), { timeout: 10_000 }).toEqual(["2", "1", "4", "0"]);
});

/** The lowest contrast of a text against the brightest point behind it, measured on the drawn picture; 0 when a point was not painted (no scene draws pure black). */
async function contrast(page: Page, selector: string): Promise<number> {
  const el = page.locator(selector).first();
  const box = (await el.boundingBox())!;
  const ink = await el.evaluate((e) => getComputedStyle(e).color);
  await el.evaluate((e) => { e.style.color = "transparent"; e.querySelectorAll<HTMLElement>("*").forEach((c) => { c.style.color = "transparent"; }); });
  const picture = (await page.screenshot({ clip: box })).toString("base64");
  await el.evaluate((e) => { e.style.color = ""; e.querySelectorAll<HTMLElement>("*").forEach((c) => { c.style.color = ""; }); });
  return page.evaluate(async ([src, color]) => {
    const light = (r: number, g: number, b: number) => [r, g, b].map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i]!, 0);
    const image = new Image();
    image.src = `data:image/png;base64,${src}`;
    await image.decode();
    const canvas = document.createElement("canvas");
    [canvas.width, canvas.height] = [image.width, image.height];
    const pen = canvas.getContext("2d")!;
    pen.drawImage(image, 0, 0);
    const { data } = pen.getImageData(0, 0, image.width, image.height);
    let brightest = 0;
    for (let i = 0; i < data.length; i += 4) if (data[i]! + data[i + 1]! + data[i + 2]! === 0) return 0;
    for (let i = 0; i < data.length; i += 4) brightest = Math.max(brightest, light(data[i]!, data[i + 1]!, data[i + 2]!));
    const [r, g, b] = color!.match(/[\d.]+/g)!.map(Number);
    return (light(r!, g!, b!) + 0.05) / (brightest + 0.05);
  }, [picture, ink] as const);
}

for (const [width, height] of [[390, 844], [1522, 698]] as const) {
  test(`text on a picture is readable at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ reducedMotion: "reduce" }); // the scenes at rest
    await open(page, true);
    for (const [selector, least] of [[".hero h1", 3], [".hero .lead", 4.5], [".hours li:nth-child(1)", 4.5], [".hours li:nth-child(3)", 4.5]] as const) {
      expect.soft(await contrast(page, selector), selector).toBeGreaterThanOrEqual(least);
    }
    await page.evaluate(() => document.getElementById("contact")!.scrollIntoView());
    await page.waitForTimeout(300);
    for (const [selector, least] of [[".end h2", 3], [".end p", 4.5]] as const) expect.soft(await contrast(page, selector), selector).toBeGreaterThanOrEqual(least);
  });
}

test("stays light", async ({ page }) => {
  const sizes: Promise<number>[] = [], fonts: Promise<number>[] = [];
  page.on("response", (r) => {
    const kind = r.request().resourceType();
    if (["document", "script", "stylesheet"].includes(kind)) sizes.push(r.body().then((b) => gzipSync(b).length));
    if (kind === "font") fonts.push(r.body().then((b) => b.length));
  });
  await open(page);
  await page.evaluate(async () => { for (const id of ["day", "who"]) { document.getElementById(id)!.scrollIntoView(); await new Promise((done) => setTimeout(done, 300)); } await document.fonts.ready; });
  const sum = async (all: Promise<number>[]) => (await Promise.all(all)).reduce((a, b) => a + b, 0);
  expect(await sum(sizes)).toBeLessThan(40_000);
  expect(await sum(fonts)).toBeLessThan(150_000);
});
