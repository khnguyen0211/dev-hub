// Answers every API request of a page from ui-fixtures.ts, so the UI checks need no server data and can show an error or a
// thousand rows on demand. A request without a fixture is a failure of the test, never a silent 404.
import type { Page } from "@playwright/test";
import * as f from "./ui-fixtures";

const P = `/api/v1/projects/${f.PROJECT}`;
type Answer = { status?: number; body: unknown };
const error = (status: number, code: string, cause: string, fix: string): Answer => ({ status, body: { error: { code, message: cause, cause, fix, details: {} } } });
const DOWN = error(500, "internal_error", "The server could not read the list from its database.", "Try again in a minute; tell the admin when it stays.");

/** The answer for one GET; undefined when no fixture knows the path. */
function answer(url: URL, state: f.UiState, signedIn: boolean): Answer | undefined {
  const s = state === "error" ? "normal" : state;
  const path = decodeURIComponent(url.pathname);
  // What the frame of the app needs works in every state: a broken list must not hide the page around it.
  const frame: Record<string, unknown> = {
    "/api/v1/auth/session": { user: signedIn ? f.me : null }, "/api/ready": { status: "ready" }, "/api/v1/projects": f.projects(s),
    "/api/v1/meta": { server_version: "0.0.0", commit: "abc1234", mcp_path: "/mcp", min_plugin_version: "0.2.0" }, [P]: f.project(s),
  };
  if (path in frame) return { body: frame[path] };
  if (state === "error") {
    if (path.startsWith("/api/v1/join/") || path.startsWith("/api/v1/connect/")) return error(404, "not_found", "Unknown.", "Ask for a new one.");
    return DOWN;
  }
  const older = url.searchParams.has("cursor") || url.searchParams.has("before"); // the page after a full one is the last one
  const lists: Record<string, () => unknown> = {
    [`${P}/overview`]: () => f.overview(s), [`${P}/folders`]: () => f.folders(s), [`${P}/users`]: () => f.users(s),
    [`${P}/tree`]: () => (older ? { ...f.tree(s), files: [], next_cursor: null } : f.tree(s)),
    [`${P}/revisions`]: () => (older ? [] : f.revisions(s)), [`${P}/files/versions`]: () => f.versions(),
    [`${P}/files/lines`]: () => f.lines(url.searchParams.get("path") ?? "", s), [`${P}/builds`]: () => (older ? [] : f.builds(s)),
    [`${P}/runs`]: () => (older ? { runs: [f.run(30, s)], next_cursor: null } : f.runs(s)),
    [`${P}/activity`]: () => (older ? { entries: [], next_cursor: null } : f.activity(s)), [`${P}/invitations`]: () => f.invitations(s),
    "/api/v1/me/invitations": () => f.myInvitations(s), "/api/v1/me/devices": () => f.devices(s),
    "/api/v1/storage/status": () => ({ local: { files: 9, bytes: 9e6, cache_bytes: 0, cache_max_bytes: 1e10, free_bytes: 5e10 },
      remote: { state: "up", kind: "s3", name: "r2-main", stored: 9, waiting: 0, failing: 0, last_error: null, last_success_at: null } }),
  };
  if (lists[path]) return { body: lists[path]() };
  const log = /\/runs\/(\d+)\/files\/([^/]+)\/lines$/.exec(path);
  if (log) return { body: f.log(Number(log[1]), log[2] ?? "", s) };
  const run = /\/runs\/(\d+)$/.exec(path);
  if (run) return { body: f.run(Number(run[1]), s) };
  const notes = /\/builds\/([^/]+)\/files\/([^/]+)\/lines$/.exec(path);
  if (notes) return { body: { ...f.log(1, notes[2] ?? "", s), version: notes[1], published_by: "An Tran @ dev-pc", published_at: "2026-12-22T09:30:00Z" } };
  const build = /\/builds\/([^/]+)$/.exec(path);
  if (build) return { body: f.buildDetail(build[1] ?? "", s) };
  if (path.startsWith("/api/v1/join/")) return { body: f.joinPreview };
  if (path.startsWith("/api/v1/connect/")) return { body: f.connectView };
  return undefined;
}

/** Installs the fake API; answers the list of requests that had no fixture (must stay empty). */
export async function mockApi(page: Page, state: f.UiState, signedIn: boolean): Promise<string[]> {
  const unknown: string[] = [];
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const login = request.url().endsWith("/auth/login") ? error(401, "unauthorized", "The e-mail or the password is wrong.", "Check both and try again.") : undefined;
    const found = login ?? (request.method() === "GET" ? answer(new URL(request.url()), state, signedIn) : undefined);
    if (!found) unknown.push(`${request.method()} ${request.url()}`);
    await route.fulfill({ status: found?.status ?? 200, contentType: "application/json", body: JSON.stringify(found?.body ?? {}) });
  });
  return unknown;
}
