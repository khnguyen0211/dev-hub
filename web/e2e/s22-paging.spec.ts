// S22 "More than one page": An opens a project with 130 runs, 130 builds and 1,100 files (left by scripts/e2e.py) and reaches the
// oldest of each. Screenshots: ../test-output/s22/<colour scheme>-<page>.png.
import { expect, test, type Page } from "@playwright/test";

const email = process.env.DEVHUB_E2E_EMAIL ?? "";
const password = process.env.DEVHUB_E2E_PASSWORD ?? "";
const P = "/p/paging-project";

const shot = (page: Page, name: string) => page.screenshot({ path: `../test-output/s22/${test.info().project.name}-${name}.png` });

test("S22 every run, build, activity and file is reached", async ({ page }) => {
  test.skip(!email || !password, "DEVHUB_E2E_EMAIL and DEVHUB_E2E_PASSWORD are set by scripts/e2e.py");
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => { if (message.type() === "error") errors.push(message.text().slice(0, 200)); });
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/p\/[^/]+\/overview/);

  await test.step("runs: 100 and more, then all 130; the oldest opens", async () => {
    await page.goto(`${P}/runs`);
    const header = page.getByRole("region", { name: "Runs" }).locator(".shelf-h");
    await expect(header).toContainText("Runs · 100+");
    const more = page.getByRole("button", { name: "Load older runs" });
    await more.scrollIntoViewIfNeeded();
    await shot(page, "runs-more");
    await more.press("Enter"); // reached and pressed with the keyboard
    await expect(header).toContainText(/Runs · 130$/);
    await expect(more).toHaveCount(0);
    await page.getByRole("treeitem", { name: /^#1 paging-1/ }).click();
    await expect(page).toHaveURL(/run=1$/);
    await page.locator(".open-file", { hasText: "bench.log" }).click();
    await expect(page.locator(".logv")).toContainText("INFO run 1");
    await shot(page, "runs-oldest");
  });

  await test.step("builds: 100 and more, then all 130; the oldest opens and knows its 65 runs", async () => {
    await page.goto(`${P}/builds`);
    const header = page.getByRole("region", { name: "Builds" }).locator(".shelf-h");
    await expect(header).toContainText("Builds · 100+");
    await page.getByRole("button", { name: "Load older builds" }).click();
    await expect(header).toContainText(/Builds · 130(?!\+)/);
    // A full last page may have a next one: 130 rows are one full page and one that is not, so the button is gone.
    await expect(page.getByRole("button", { name: "Load older builds" })).toHaveCount(0);
    await page.getByRole("tree", { name: "Builds" }).getByText("1.0.0/", { exact: true }).click();
    await expect(page.locator(".chain")).toContainText("1.0.0");
    await expect(page.getByRole("button", { name: /paging-\d+ ?· ?0 errors$/ })).toHaveCount(65);
    await shot(page, "builds-oldest");
  });

  await test.step("activity: the older entries follow the newer ones", async () => {
    await page.goto(`${P}/activity`);
    const rows = page.getByRole("table", { name: "Activity" }).locator("tbody tr");
    await expect(rows).toHaveCount(200);
    await page.getByRole("button", { name: "Load older activity" }).click();
    await expect.poll(() => rows.count()).toBeGreaterThan(260); // 130 runs, 130 builds, 2 pushes, the project
    await expect(page.getByRole("button", { name: "Load older activity" })).toHaveCount(0);
    await rows.last().scrollIntoViewIfNeeded();
    await shot(page, "activity-oldest");
  });

  await test.step("files: all 1,100 are in the tree; the last one opens", async () => {
    await page.goto(`${P}/files`);
    const tree = page.getByRole("tree", { name: "Project files" });
    await expect(tree.getByRole("treeitem", { name: /^notes\// }).first()).toContainText("1100");
    await page.getByPlaceholder("Filter by name").fill("note-1099");
    await tree.getByText("note-1099.md").click();
    await expect(page.getByRole("region", { name: "Viewer" })).toContainText("notes/10/note-1099.md");
    await shot(page, "files-last");
  });

  expect(errors).toEqual([]);
});
