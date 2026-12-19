// The Structure panel (plan 005 T12): the setting is a switch for owners only, folders show who created them, and a
// refused folder shows the server's cause and fix under the path.
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, renderAt } from "../../test-support";
import { StructurePanel } from "./structure-panel";

const P = "/api/v1/projects/sample-project";
const project = (on: boolean) => ({ name: "sample-project", description: "", role: "owner", created_by: "An Tran",
  created_at: "2026-12-17T00:00:00Z", permissions: [], push_creates_folders: on });
const folders = [
  { id: "f0", path: "", description: "", allowed_extensions: [], is_open: false, created_by: "An Tran", created_at: "2026-12-17T00:00:00Z", created_revision: null },
  { id: "f1", path: "Logs", description: "Logs per ticket", allowed_extensions: [".md"], is_open: false, created_by: "An Tran @ dev-pc", created_at: "2026-12-17T00:00:00Z", created_revision: null },
  { id: "f2", path: "Logs/DEMO-142", description: "", allowed_extensions: [".md"], is_open: false, created_by: "Binh Le @ test-pc", created_at: "2026-12-18T00:00:00Z", created_revision: 14 },
];

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("StructurePanel", () => {
  it("lets an owner turn the setting off and lists who created each folder", async () => {
    let on = true; // the server's state: GET answers what PATCH set
    const calls = fakeApi({ [`GET ${P}`]: () => ({ body: project(on) }), [`GET ${P}/folders`]: { body: folders },
      [`PATCH ${P}`]: () => { on = false; return { body: project(false) }; } });
    renderAt("/", "/", <StructurePanel project="sample-project" canManage />);
    const row = within((await screen.findByText("Logs/DEMO-142/")).closest("tr")!);
    expect(row.getByText(/Binh Le @ test-pc/)).toBeTruthy();
    expect(row.getByText(/push r14/)).toBeTruthy();
    expect(screen.queryByText(/open/i)).toBeNull();
    const toggle = await screen.findByLabelText("Pushes create folders");
    await waitFor(() => expect((toggle as HTMLInputElement).checked).toBe(true));
    fireEvent.click(toggle);
    await waitFor(() => expect(calls).toContainEqual({ request: `PATCH ${P}`, body: { push_creates_folders: false } }));
    await waitFor(() => expect((toggle as HTMLInputElement).checked).toBe(false));
  });

  it("shows a member the setting without a switch", async () => {
    fakeApi({ [`GET ${P}`]: { body: project(false) }, [`GET ${P}/folders`]: { body: folders } });
    renderAt("/", "/", <StructurePanel project="sample-project" canManage={false} />);
    expect(await screen.findByText("off")).toBeTruthy();
    expect(screen.queryByRole("checkbox")).toBeNull();
    expect(screen.queryByRole("button", { name: "Folder" })).toBeNull();
  });

  it("shows the server's case-clash refusal under the path of the folder dialog", async () => {
    fakeApi({ [`GET ${P}`]: { body: project(true) }, [`GET ${P}/folders`]: { body: folders },
      [`POST ${P}/folders`]: { status: 409, body: { error: { code: "conflict", message: "",
        cause: "logs/ differs only in letter case from Logs/, which exists.", fix: "Use Logs/DEMO-150.",
        details: { problems: [{ path: "logs/DEMO-150", code: "name_case_clash", message: "logs/ differs only in letter case from Logs/, which exists.", fix: "Use Logs/DEMO-150." }] } } } } });
    renderAt("/", "/", <StructurePanel project="sample-project" canManage />);
    fireEvent.click(await screen.findByRole("button", { name: "Folder" }));
    const dialog = within(await screen.findByRole("dialog"));
    fireEvent.change(dialog.getByLabelText("Path"), { target: { value: "logs/DEMO-150" } });
    fireEvent.click(dialog.getByRole("button", { name: "Save" }));
    const alert = await dialog.findByRole("alert");
    expect(alert.textContent).toContain("differs only in letter case from Logs/");
    expect(alert.textContent).toContain("Use Logs/DEMO-150.");
    expect(dialog.getByLabelText("Path").getAttribute("aria-invalid")).toBe("true");
  });
});
