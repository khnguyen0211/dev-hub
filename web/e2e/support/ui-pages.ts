// Every page of the app and the states it is checked in (plan 009 D9.3). A new route gets a row here.
import { expect, type Page } from "@playwright/test";
import { mockApi } from "./mock-api";
import { builds, PROJECT, runs, type UiState } from "./ui-fixtures";

export type UiCase = { page: string; state: UiState; path: string; signedIn: boolean; act?: (page: Page) => Promise<void> };

const P = `/p/${PROJECT}`;
const all: UiState[] = ["normal", "empty", "long", "many", "error"];
const each = (page: string, path: string, states: UiState[], signedIn = true): UiCase[] => states.map((state) => ({ page, path, state, signedIn }));
const longBuild = builds("long")[0]!;
const longRun = runs("long").runs[0]!;
const open = (path: string, query: Record<string, string>) => `${P}/${path}?${new URLSearchParams(query)}`;

// The title each page sets (routes.tsx). An unknown route ends on the overview, so without this a lost page would pass.
const TITLES: Record<string, [en: string, vi: string]> = {
  login: ["Sign in", "Đăng nhập"], join: ["Join", "Tham gia"], connect: ["Connect", "Kết nối"], overview: ["Overview", "Tổng quan"],
  files: ["Files", "Tệp"], "file-open": ["Files", "Tệp"], builds: ["Builds", "Build"], "build-archive": ["Builds", "Build"],
  "build-file": ["Builds", "Build"], runs: ["Runs", "Run"], "run-log": ["Runs", "Run"], activity: ["Activity", "Hoạt động"],
  projects: ["Projects", "Dự án"], "folder-dialog": ["Projects", "Dự án"], invitations: ["Invitations", "Lời mời"],
  devices: ["My devices", "Thiết bị của tôi"], roadmap: ["Roadmap", "Lộ trình"],
};
// The causes mock-api.ts answers with, and what the join and connect pages say about a dead link.
const FAILURE = /could not read the list|password is wrong|no longer valid|không còn hiệu lực|already used|đã dùng rồi/;

const submitLogin = async (page: Page) => {
  await page.locator("input[type=email]").fill("an@example.com");
  await page.locator("input[type=password]").fill("not-the-password");
  await page.locator("button[type=submit]").click();
  await expect(page.locator("[role=alert]").first()).toBeVisible();
};

export const UI_CASES: UiCase[] = [
  { page: "login", path: "/login", state: "normal", signedIn: false },
  { page: "login", path: "/login", state: "error", signedIn: false, act: submitLogin },
  ...each("join", "/join/dhi_sample", ["normal", "error"], false),
  ...each("connect", "/connect?request=dhq_sample", ["normal", "error"]),
  ...each("overview", `${P}/overview`, all),
  ...each("files", `${P}/files`, all),
  ...each("file-open", open("files", { path: "knowledge/protocol.md" }), ["normal", "long"]),
  ...each("builds", `${P}/builds`, all),
  { page: "build-archive", path: open("builds", { version: "1.4.0", file: "symbols.zip" }), state: "normal", signedIn: true },
  { page: "build-file", path: open("builds", { version: longBuild.version, file: longBuild.files[0]!.name }), state: "long", signedIn: true },
  ...each("runs", `${P}/runs`, all),
  { page: "run-log", path: open("runs", { run: "7", file: "service.log" }), state: "normal", signedIn: true },
  { page: "run-log", path: open("runs", { run: String(longRun.number), file: longRun.files[0]!.name }), state: "long", signedIn: true },
  ...each("activity", `${P}/activity`, all),
  ...each("projects", `/projects?project=${PROJECT}`, ["normal", "long", "many", "error"]),
  { page: "folder-dialog", path: `/projects?project=${PROJECT}`, state: "normal", signedIn: true,
    act: async (page) => {
      await page.getByRole("button", { name: /^(Folder|Thư mục)$/ }).click();
      await expect(page.getByRole("dialog")).toBeVisible();
      // The click may have scrolled the page behind the dialog, a little more or less each time.
      await page.evaluate(() => document.querySelectorAll("*").forEach((el) => { el.scrollTop = 0; }));
    } },
  ...each("invitations", "/invitations", ["normal", "empty", "long", "error"]),
  ...each("devices", "/devices", ["normal", "empty", "long", "error"]),
  ...each("roadmap", "/roadmap", ["normal"]),
];

export type Opened = { unknown: string[]; errors: string[] };

/** Opens the page of a case on fixed data and at a fixed time, and waits until it is at rest. */
export async function openCase(page: Page, ui: UiCase, look: { lang: "en" | "vi"; theme: "light" | "dark" }): Promise<Opened> {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (message) => {
    const refused = ui.state === "error" && message.text().startsWith("Failed to load resource"); // the browser's line for our 500
    if (message.type() === "error" && !refused) errors.push(message.text().slice(0, 300));
  });
  await page.clock.setFixedTime(new Date("2026-12-23T03:00:00Z"));
  await page.addInitScript(([lang, theme]) => {
    localStorage.setItem("dh-lang", lang);
    localStorage.setItem("dh-theme", theme);
  }, [look.lang, look.theme] as const);
  const unknown = await mockApi(page, ui.state, ui.signedIn);
  await page.goto(ui.path);
  await expect(page.locator(".sk, .skeleton, [aria-busy=true]")).toHaveCount(0, { timeout: 15_000 });
  await page.evaluate(() => document.fonts.ready);
  if (ui.act) await ui.act(page);
  await expect(page).toHaveTitle(`DevHub - ${TITLES[ui.page]?.[look.lang === "en" ? 0 : 1]}`);
  expect(new URL(page.url()).pathname, "the page is the one asked for").toBe(new URL(ui.path, "http://x").pathname);
  if (ui.state === "error") await expect(page.getByText(FAILURE).first(), "a failed request is shown").toBeVisible();
  return { unknown, errors };
}
