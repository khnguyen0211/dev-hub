// S11 "Review in the web": An (owner of sample-project) signs in and walks every page on real data (left by
// e2e.py S1–S15).
// Theme follows the project's colour scheme (light / dark, theme "system"); screenshots go to
// ../test-output/s11/<project>-<page>.png for a person to look at.
import { expect, test, type Page } from "@playwright/test";

const email = process.env.DEVHUB_E2E_EMAIL ?? "";
const password = process.env.DEVHUB_E2E_PASSWORD ?? "";
const project = "sample-project";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `../test-output/s11/${test.info().project.name}-${name}.png` });
}

test.beforeEach(async ({ page }) => {
  test.skip(!email || !password, "DEVHUB_E2E_EMAIL and DEVHUB_E2E_PASSWORD are set by scripts/e2e.py");
  await page.goto("/login");
  await expect(page.getByText("server ready")).toBeVisible(); // the sign-in page reaches /api/ready
  await shot(page, "login");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/p\/[^/]+\/overview/); // the first project by name; An has two
  await page.goto(`/p/${project}/overview`);
});

test("S11 an owner reviews every page", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  // Console errors too: a Content-Security-Policy violation (a blocked font, script or image) only logs here.
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(`console: ${message.text().slice(0, 200)}`);
  });
  page.on("response", (response) => {
    if (response.url().includes("/api/") && response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
  });

  await test.step("overview: lineage, readiness, recent runs, activity", async () => {
    await expect(page.getByRole("img", { name: /Lineage/ })).toBeVisible();
    await expect(page.locator(".chk").first()).toBeVisible();
    await expect(page.getByRole("table", { name: "Recent runs" })).toContainText("rc4-bench-run");
    await expect(page.getByRole("table", { name: "Activity" })).toContainText("An Tran"); // newest entries: S14's users
    await shot(page, "overview");
  });

  await test.step("files: tree at a revision, versions, viewer", async () => {
    await page.getByRole("link", { name: /^Files/ }).click();
    await page.getByRole("tree", { name: "Project files" }).getByText("firmware-update-flow.md").click();
    await expect(page.getByRole("region", { name: "Viewer" })).toContainText("firmware-update-flow.md");
    await expect(page.getByRole("region", { name: "Details" })).toContainText("File versions");
    await page.getByRole("combobox", { name: "Revision" }).selectOption({ index: 1 });
    await expect(page).toHaveURL(/revision=/);
    await shot(page, "files");
  });

  await test.step("builds: chain commit → revision → build → runs", async () => {
    await page.getByRole("link", { name: /^Builds/ }).click();
    await expect(page.locator(".chain")).toContainText("1.4.2-rc4");
    await expect(page.getByRole("table", { name: "Build files" })).toContainText("SHA-256");
    await shot(page, "builds");
  });

  await test.step("runs: filters and log viewer with lineage", async () => {
    await page.getByRole("link", { name: /^Runs/ }).click();
    await expect(page.locator(".logv .err").first()).toBeVisible();
    await page.getByRole("textbox", { name: "Filter lines" }).fill("FATAL");
    await page.getByRole("button", { name: "Filter", exact: true }).click();
    await expect(page.locator(".logv [data-line]")).toHaveCount(1);
    await page.getByRole("radio", { name: "With errors" }).click();
    await expect(page.getByRole("tree", { name: "Runs" })).toContainText("rc4-bench-run");
    await shot(page, "runs");
  });

  await test.step("activity: refusals filter", async () => {
    await page.getByRole("link", { name: /^Activity/ }).click();
    await page.getByRole("radio", { name: "Refused only" }).click();
    await expect(page.getByRole("table", { name: "Activity" })).toContainText("refused");
    await shot(page, "activity");
  });

  await test.step("projects: users with their devices, structure", async () => {
    await page.getByRole("link", { name: /^Projects/ }).click();
    await expect(page).toHaveURL(new RegExp(`/projects\\?project=${project}`));
    const users = page.getByRole("table", { name: "Users" });
    await expect(users).toContainText("Binh Le");
    await expect(users).toContainText("test-rig-1");
    await expect(page.getByRole("table", { name: "Folders" })).toContainText("knowledge");
    await shot(page, "projects");
  });

  await test.step("my devices and invitations", async () => {
    await page.getByRole("link", { name: /^My devices/ }).click();
    await expect(page.getByRole("table", { name: "My devices" })).toContainText("dev-pc");
    await shot(page, "devices");
    await page.getByRole("link", { name: /^Invitations/ }).click();
    await expect(page.getByRole("heading", { name: "Invitations for you" })).toBeVisible();
    await shot(page, "invitations");
  });

  await test.step("roadmap", async () => {
    await page.getByRole("link", { name: /Team/ }).click();
    await expect(page.locator("#phase-2")).toBeVisible();
    await shot(page, "roadmap");
  });

  expect(errors, "no page errors and no failed API calls").toEqual([]);
});
