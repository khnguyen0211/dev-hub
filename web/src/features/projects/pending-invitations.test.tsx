// "New link" on a pending invitation: the dialog shows the link as before; the e-mail adds one toast, or nothing.
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { fakeApi, renderAt } from "../../test-support";
import { PendingInvitations } from "./pending-invitations";

const LIST = "GET /api/v1/projects/sample-project/invitations";
const NEW_LINK = "POST /api/v1/projects/sample-project/invitations/i-1/link";
const pending = { id: "i-1", email: "qa.lead@example.com", role: "member", invited_by: "An Tran", created_at: "2026-12-20T10:00:00Z", expires_at: "2099-12-27T10:00:00Z" };
const renewed = (mail_status: string) => ({ body: { invitation: pending, link: "https://hub.example.com/join/dhi_newnewnewnewnewnewnew", mail_status } });
const press = async () => {
  renderAt("/", "/", <PendingInvitations project="sample-project" canManage />);
  fireEvent.click(await screen.findByRole("button", { name: "New link for qa.lead@example.com" }));
};

afterEach(cleanup);

describe("PendingInvitations, New link", () => {
  it("shows the link and toasts that the new link was e-mailed", async () => {
    fakeApi({ [LIST]: { body: [pending] }, [NEW_LINK]: renewed("sent") });
    await press();
    expect(await screen.findByText("New link e-mailed to qa.lead@example.com.")).toBeTruthy();
    expect(screen.getByLabelText("Invitation link")).toBeTruthy();
  });

  it("toasts the failure and still gives the link", async () => {
    fakeApi({ [LIST]: { body: [pending] }, [NEW_LINK]: renewed("failed") });
    await press();
    expect((await screen.findByRole("alert")).textContent).toContain("Could not send the e-mail.");
    expect(screen.getByLabelText("Invitation link")).toBeTruthy();
  });

  it("adds nothing without a mail provider", async () => {
    fakeApi({ [LIST]: { body: [pending] }, [NEW_LINK]: renewed("off") });
    await press();
    expect(await screen.findByLabelText("Invitation link")).toBeTruthy();
    expect(screen.queryByText(/e-mailed/)).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("PendingInvitations, a failure toast over the New link dialog", () => {
  it("can be closed without closing the dialog, so the link is not lost", async () => {
    fakeApi({ [LIST]: { body: [pending] }, [NEW_LINK]: renewed("failed") });
    await press();
    const alert = await screen.findByRole("alert");
    expect(await screen.findByRole("dialog")).toBeTruthy();
    const close = within(alert).getByRole("button", { name: "Close" });
    fireEvent.pointerDown(close);
    fireEvent.click(close);
    await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
    expect(screen.getByRole("dialog")).toBeTruthy();
    expect(screen.getByLabelText("Invitation link").textContent).toContain("/join/dhi_new");
  });
});
