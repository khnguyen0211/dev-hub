// The rail keeps the project being looked at: its Projects link opens that project's page, not the first by name.
import { cleanup, screen } from "@testing-library/react";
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
});
