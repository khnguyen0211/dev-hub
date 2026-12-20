// The rail keeps the project being looked at: its Projects link opens that project's page, not the first by name.
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, me, renderAt } from "../../test-support";
import { Rail } from "./Rail";

const summary = (name: string) => ({ name, description: "", role: "owner" as const, revision: 3, file_count: 4, build_count: 1, run_count: 1, newest_build: null });

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("Rail", () => {
  it("links Projects to the current project", async () => {
    fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, "GET /api/v1/me/invitations": { body: [] }, "GET /api/v1/me/devices": { body: [] } });
    renderAt("/p/sample-project/overview", "/p/:project/overview",
      <Rail projects={[summary("bench-lab"), summary("sample-project")]} current="sample-project" />);
    const link = await screen.findByRole("link", { name: /^Projects/ });
    expect(link.getAttribute("href")).toBe("/projects?project=sample-project");
  });

  it("links Projects to the plain page outside a project", async () => {
    fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, "GET /api/v1/me/invitations": { body: [] }, "GET /api/v1/me/devices": { body: [] } });
    renderAt("/devices", "/devices", <Rail projects={[summary("bench-lab")]} />);
    expect((await screen.findByRole("link", { name: /^Projects/ })).getAttribute("href")).toBe("/projects");
  });

  it("asks before signing out, and signs out only on confirm", async () => {
    const calls = fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, "GET /api/v1/me/invitations": { body: [] },
      "GET /api/v1/me/devices": { body: [] }, "POST /api/v1/auth/logout": { status: 204 } });
    renderAt("/devices", "/devices", <Rail projects={[summary("bench-lab")]} />);
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("Sign out of dev-hub?")).toBeTruthy();
    expect(calls.some((c) => c.request === "POST /api/v1/auth/logout")).toBe(false);
    fireEvent.click(screen.getByRole("button", { name: "Stay signed in" }));
    await waitFor(() => expect(screen.queryByText("Sign out of dev-hub?")).toBeNull());
    expect(calls.some((c) => c.request === "POST /api/v1/auth/logout")).toBe(false);
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Sign out" })); // the confirm button
    await waitFor(() => expect(calls.some((c) => c.request === "POST /api/v1/auth/logout")).toBe(true));
  });

  it("collapses to icons and remembers it", async () => {
    localStorage.removeItem("dh-rail-collapsed");
    fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, "GET /api/v1/me/invitations": { body: [] }, "GET /api/v1/me/devices": { body: [] } });
    renderAt("/devices", "/devices", <Rail projects={[summary("bench-lab")]} />);
    fireEvent.click(await screen.findByRole("button", { name: "Collapse menu" }));
    expect(document.querySelector(".rail.collapsed")).not.toBeNull();
    expect(localStorage.getItem("dh-rail-collapsed")).toBe("1");
    localStorage.removeItem("dh-rail-collapsed");
  });
});
