// The Users panel renders what the API allows (tech design A11): actions from `permissions` and `is_you`, refusals as
// the server words them.
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, refusal, renderAt } from "../../test-support";
import { ProjectUsersPanel } from "./project-users-panel";

const users = (you: "An Tran" | "Binh Le") => [
  { user_id: "u-an", name: "An Tran", email: "an@example.com", role: "owner", devices: ["dev-pc"], last_active_at: "2026-12-17T04:00:00Z", is_you: you === "An Tran" },
  { user_id: "u-binh", name: "Binh Le", email: "binh@example.com", role: "member", devices: [], last_active_at: null, is_you: you === "Binh Le" },
];
const LIST = "GET /api/v1/projects/sample-project/users";
const open = (canManage: boolean, onLeft = vi.fn()) => {
  renderAt("/", "/", <ProjectUsersPanel project="sample-project" canManage={canManage} onLeft={onLeft} />);
  return onLeft;
};
const row = async (email: string) => within((await screen.findByText(email)).closest("tr")!);

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("ProjectUsersPanel", () => {
  it("shows a member the users and their roles, with Leave as the only action", async () => {
    fakeApi({ [LIST]: { body: users("Binh Le") } });
    open(false);
    expect((await row("an@example.com")).getByText("dev-pc")).toBeTruthy();
    expect(screen.queryAllByRole("combobox")).toEqual([]);
    expect(screen.queryByRole("form", { name: "Invite a user" })).toBeNull();
    const names = within(screen.getByRole("table")).getAllByRole("button").map((b) => b.textContent);
    expect(names).toEqual(["Leave"]);
  });

  it("lets an owner change a role and remove another user after a confirmation", async () => {
    const calls = fakeApi({
      [LIST]: { body: users("An Tran") },
      "PUT /api/v1/projects/sample-project/users/u-binh": { body: users("An Tran") },
      "DELETE /api/v1/projects/sample-project/users/u-binh": { body: users("An Tran").slice(0, 1) },
    });
    open(true);
    fireEvent.change(await screen.findByLabelText("Role of Binh Le"), { target: { value: "owner" } });
    await waitFor(() => expect(calls).toContainEqual({ request: "PUT /api/v1/projects/sample-project/users/u-binh", body: { role: "owner" } }));
    fireEvent.click(screen.getByRole("button", { name: "Remove Binh Le" }));
    expect(calls.some((c) => c.request.startsWith("DELETE"))).toBe(false);
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Remove" }));
    await waitFor(() => expect(screen.queryByText("binh@example.com")).toBeNull());
  });

  it("shows why the last owner cannot leave", async () => {
    fakeApi({
      [LIST]: { body: users("An Tran") },
      "POST /api/v1/projects/sample-project/leave": refusal(409, "conflict", "A project keeps at least one owner."),
    });
    const onLeft = open(true);
    fireEvent.click(await screen.findByRole("button", { name: "Leave" }));
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Leave" }));
    expect((await screen.findByRole("alert")).textContent).toContain("A project keeps at least one owner.");
    expect(onLeft).not.toHaveBeenCalled();
  });

  it("invites by e-mail and shows the link once", async () => {
    const invitation = { id: "i-1", email: "chi@example.com", role: "member", invited_by: "An Tran", created_at: "2026-12-17T04:00:00Z", expires_at: "2026-12-24T04:00:00Z" };
    const calls = fakeApi({
      [LIST]: { body: users("An Tran") },
      "POST /api/v1/projects/sample-project/invitations": { status: 201, body: { invitation, link: "http://localhost/join/dhi_sample" } },
    });
    open(true);
    fireEvent.change(await screen.findByLabelText("E-mail to invite"), { target: { value: "chi@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: "Invite" }));
    expect(await screen.findByText("http://localhost/join/dhi_sample")).toBeTruthy();
    expect(calls.find((c) => c.request.startsWith("POST"))?.body).toEqual({ email: "chi@example.com", role: "member" });
  });
});
