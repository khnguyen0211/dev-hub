// S11 "Review in the web": An (owner of sample-project) signs in and walks every page on real data (left by
// e2e.py S1–S18; plan 005 D9.5: project trees, the archive panel, release notes, the Structure switch).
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
  // The one refusal this walk provokes on purpose: the folder dialog's case clash. Only while its Save is pressed,
  // only once, only `name_case_clash`; the browser's own "Failed to load resource" line for it goes with it.
  let provoking = false;
  let provoked = 0;
  const isProvoked = (url: string) => provoking && url.endsWith(`/projects/${project}/folders`);
  page.on("pageerror", (error) => errors.push(error.message));
  // Console errors too: a Content-Security-Policy violation (a blocked font, script or image) only logs here.
  page.on("console", (message) => {
    const expected = message.text().includes("409 (Conflict)") && isProvoked(message.location().url);
    if (message.type() === "error" && !expected) errors.push(`console: ${message.text().slice(0, 200)}`);
  });
  page.on("response", async (response) => {
    if (!response.url().includes("/api/") || response.status() < 400) return;
    if (response.status() === 409 && isProvoked(response.url())) {
      const body = (await response.json().catch(() => ({}))) as { error?: { details?: { problems?: { code?: string }[] } } };
      const code = body.error?.details?.problems?.[0]?.code;
      provoked += 1;
      if (code === "name_case_clash" && provoked === 1) return;
    }
    errors.push(`${response.status()} ${response.url()}`);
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
    await page.goto(`/p/${project}/files`); // newest revision: S17's push created Logs/E2E-3/
    await expect(page.getByRole("tree", { name: "Project files" }).getByText(/^new · r\d+$/)).toBeVisible();
    await shot(page, "files-new-folder");
  });

  await test.step("builds: project tree, chain, release notes, archive panel", async () => {
    await page.getByRole("link", { name: /^Builds/ }).click();
    const tree = page.getByRole("tree", { name: "Builds" });
    await tree.getByText("1.4.2-rc4/").click();
    await expect(page.locator(".chain")).toContainText("1.4.2-rc4");
    await expect(page.getByRole("table", { name: "Build files" })).toContainText("SHA-256");
    await shot(page, "builds");
    await tree.getByText("release-notes.md").click();
    await expect(page).toHaveURL(/version=1\.5\.0&file=release-notes\.md/);
    await expect(page.getByRole("region", { name: "Build" }).getByRole("heading", { name: "1.5.0" })).toBeVisible();
    await shot(page, "builds-release-notes");
    await tree.getByText("symbols.zip").click();
    await expect(page.locator(".arch")).toContainText("DevHub does not open archives");
    await expect(page.locator(".arch")).toContainText("devhub pull-build 1.5.0");
    await shot(page, "builds-archive");
  });

  await test.step("runs: grouped by build, archive panel, filters and log viewer with lineage", async () => {
    await page.getByRole("link", { name: /^Runs/ }).click();
    const runs = page.getByRole("tree", { name: "Runs" });
    await expect(runs).toContainText("build 1.5.0");
    await expect(runs.getByRole("treeitem", { name: /smoke-zip/ })).toContainText("–"); // errors not counted
    await runs.getByRole("treeitem", { name: /smoke-zip/ }).click();
    await runs.getByText("logs.zip").click();
    await expect(page.locator(".arch")).toContainText("devhub pull-run");
    await shot(page, "runs-archive");
    await runs.getByRole("treeitem", { name: /rc4-bench-run/ }).click();
    // A run opens as its overview with no tab; a file opens only when it is clicked (owner, 2026-12-20).
    await expect(page.locator(".ftab")).toHaveCount(0);
    await page.locator(".open-file", { hasText: ".log" }).first().click();
    await expect(page.locator(".ftab")).toHaveCount(1);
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
    await expect(page.getByRole("table", { name: "Folders" })).toContainText("Binh Le @ test-rig-1"); // created by a push
    await expect(page.getByLabel("Pushes create folders")).toBeChecked();
    await shot(page, "projects");
    await page.getByRole("button", { name: "Folder", exact: true }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel("Path").fill("logs/E2E-4");
    provoking = true;
    await dialog.getByRole("button", { name: "Save" }).click();
    await expect(dialog.getByRole("alert")).toContainText("differs only in letter case");
    provoking = false;
    // The response listener is async (it reads the body): wait for its count instead of racing it.
    await expect.poll(() => provoked, { message: "the dialog's refusal came once" }).toBe(1);
    await expect(dialog.getByRole("alert")).toContainText("Fix:");
    await shot(page, "projects-folder-clash");
    await dialog.getByRole("button", { name: "Cancel" }).click();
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

test("S11 a low window keeps the head and the foot of the menu in place", async ({ page }) => {
  await page.setViewportSize({ width: 1240, height: 600 });
  const rail = page.getByRole("complementary", { name: "Main navigation" });
  const last = rail.getByRole("link", { name: /Harness registry/ });
  await last.scrollIntoViewIfNeeded(); // only the menu scrolls to it
  await expect(last).toBeInViewport({ ratio: 1 });
  const fixed = [rail.locator(".brand"), rail.getByRole("button", { name: "Switch project" }), rail.getByRole("button", { name: "Sign out" })];
  for (const part of fixed) await expect(part).toBeInViewport({ ratio: 1 });
});
