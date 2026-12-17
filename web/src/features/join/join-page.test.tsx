// The join link: new account, existing account, another user signed in, a closed or unknown link, decline.
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, me, refusal, renderAt, type Answer } from "../../test-support";
import { JoinPage } from "./join-page";

const preview = { project: "sample-project", role: "member", invited_by: "An Tran", email: "binh@example.com", expires_at: "2026-12-24T04:00:00Z", has_user: false, state: "open" };
const signedOut: Answer = { body: { user: null } };
const LINK = "/api/v1/join/dhi_1";
const open = (link: Answer, session: Answer = signedOut, more: Record<string, Answer> = {}) => {
  const calls = fakeApi({ "GET /api/v1/auth/session": session, [`GET ${LINK}`]: link, ...more });
  return { calls, router: renderAt("/join/dhi_1", "/join/:token", <JoinPage />) };
};

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("JoinPage", () => {
  it("creates the account and opens the project", async () => {
    const { calls, router } = open({ body: preview }, signedOut, { [`POST ${LINK}`]: { status: 201, body: { ...me, name: "Binh Le" } } });
    fireEvent.change(await screen.findByLabelText("Display name"), { target: { value: "Binh Le" } });
    expect((screen.getByLabelText("E-mail") as HTMLInputElement).readOnly).toBe(true);
    const password = screen.getByLabelText("Password");
    expect(password.getAttribute("autocomplete")).toBe("new-password");
    fireEvent.change(password, { target: { value: "a-long-sample-password" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account and join" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/p/sample-project/overview"));
    expect(calls.find((c) => c.request === `POST ${LINK}`)?.body).toEqual({ display_name: "Binh Le", password: "a-long-sample-password" });
  });

  it("sends an e-mail that has an account to sign-in, then to the invitations", async () => {
    const { router } = open({ body: { ...preview, has_user: true } });
    fireEvent.click(await screen.findByRole("button", { name: "Sign in" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
    expect(router.state.location.state).toEqual({ from: "/invitations" });
  });

  it("stops when another user is signed in", async () => {
    open({ body: preview }, { body: { user: me } });
    expect(await screen.findByText("This invitation is for someone else")).toBeTruthy();
    expect(screen.queryByLabelText("Password")).toBeNull();
  });

  it("says a closed, expired or unknown link is no longer valid", async () => {
    for (const link of [{ body: { ...preview, state: "expired" } }, refusal(404, "not_found", "No such link.")]) {
      open(link);
      expect(await screen.findByText("This link is no longer valid")).toBeTruthy();
      cleanup();
    }
  });

  it("declines without an account", async () => {
    const { calls } = open({ body: preview }, signedOut, { [`POST ${LINK}/decline`]: { status: 204 } });
    fireEvent.click(await screen.findByRole("button", { name: "Decline the invitation" }));
    expect(await screen.findByText("Invitation declined")).toBeTruthy();
    expect(calls.some((c) => c.request === `POST ${LINK}/decline`)).toBe(true);
  });
});
