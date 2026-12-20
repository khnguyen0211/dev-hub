// The invite form: the invitation and its link show as before; the e-mail adds one toast, or nothing (plan 008).
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { fakeApi, refusal, renderAt } from "../../test-support";
import { InviteForm } from "./invite-form";

const INVITE = "POST /api/v1/projects/sample-project/invitations";
const made = (mail_status: string) => ({
  status: 201,
  body: {
    invitation: { id: "i-1", email: "chi@example.com", role: "member", invited_by: "An Tran", created_at: "2026-12-20T10:00:00Z", expires_at: "2026-12-27T10:00:00Z" },
    link: "https://hub.example.com/join/dhi_exampleexampleexample",
    mail_status,
  },
});
const invite = async () => {
  renderAt("/", "/", <InviteForm project="sample-project" />);
  fireEvent.change(screen.getByLabelText("E-mail to invite"), { target: { value: "chi@example.com" } });
  fireEvent.click(screen.getByRole("button", { name: "Invite" }));
};

afterEach(cleanup);

describe("InviteForm", () => {
  it("toasts that the invitation was e-mailed, and still shows the link", async () => {
    fakeApi({ [INVITE]: made("sent") });
    await invite();
    await waitFor(() => expect(screen.getByText("Invitation e-mailed to chi@example.com.")).toBeTruthy());
    expect(screen.getByLabelText("Invitation link")).toBeTruthy();
  });

  it("toasts one failure sentence when the e-mail did not go, and the invitation and link are still there", async () => {
    fakeApi({ [INVITE]: made("failed") });
    await invite();
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Could not send the e-mail. Send the link yourself.");
    expect(screen.getByLabelText("Invitation link")).toBeTruthy();
    expect(screen.getByText("chi@example.com", { selector: "b" })).toBeTruthy();
  });

  it("adds nothing when this server sends no mail", async () => {
    fakeApi({ [INVITE]: made("off") });
    await invite();
    expect(await screen.findByLabelText("Invitation link")).toBeTruthy();
    expect(screen.queryByText(/e-mailed/)).toBeNull();
    expect(screen.queryByText(/Could not send/)).toBeNull();
  });

  it("shows the server's refusal as before, with no toast", async () => {
    fakeApi({ [INVITE]: refusal(409, "conflict", "chi@example.com has a pending invitation.") });
    await invite();
    expect(await screen.findByText(/has a pending invitation/)).toBeTruthy();
    expect(screen.queryByText(/e-mailed/)).toBeNull();
  });
});
