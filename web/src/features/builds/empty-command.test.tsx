// A project with no build or no run shows the command in the middle section (room to read it), with a one-click copy
// icon; the narrow tree column only says the list is empty.
import { cleanup, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, renderAt } from "../../test-support";
import { RunsPage } from "../runs/runs-page";
import { BuildsPage } from "./builds-page";

const PROJECT = "/api/v1/projects/sample-project";
const writeText = vi.fn(async () => {});

function open(page: "builds" | "runs") {
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  fakeApi({ [`GET ${PROJECT}/builds`]: { body: [] }, [`GET ${PROJECT}/runs`]: { body: { runs: [], next_cursor: null } } });
  renderAt(`/p/sample-project/${page}`, `/p/:project/${page}`, page === "builds" ? <BuildsPage /> : <RunsPage />);
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); writeText.mockClear(); });

describe.each([
  ["builds", "Build", "devhub publish-build 1.0.0 out/Setup.exe out/notes.md"],
  ["runs", "Run", "devhub push-run smoke --build 1.0.0 service.log env.json"],
] as const)("the empty %s page", (page, viewer, command) => {
  it("shows the command in the middle section only, and copies it with the icon", async () => {
    open(page);
    const middle = within(screen.getByRole("region", { name: viewer }));
    expect(await middle.findByText(command)).toBeTruthy();
    expect(screen.getAllByText(command)).toHaveLength(1);
    fireEvent.click(middle.getByRole("button", { name: "Copy" }));
    expect(writeText).toHaveBeenCalledWith(command);
    expect(await middle.findByRole("button", { name: "Copied" })).toBeTruthy();
  });
});
