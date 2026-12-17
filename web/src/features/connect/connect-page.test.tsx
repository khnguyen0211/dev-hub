// The connect page: sign in in place, the client's own name as text, Allow, Deny, and a request that is gone.
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, me, refusal, renderAt, type Answer } from "../../test-support";
import { ConnectPage } from "./connect-page";

const view = {
  client_name: "<b>Claude Code</b>", redirect_host: "localhost:53682", devices: ["dev-pc"], suggested_device: "dev-pc",
  projects: [{ name: "sample-project", role: "owner" }, { name: "firmware-tools", role: "member" }], expires_at: "2026-12-17T05:00:00Z",
};
const REQUEST = "GET /api/v1/connect/dhq_1";
const back = "http://localhost:53682/callback?code=sample";
const open = (url = "/connect?request=dhq_1") => {
  const leave = vi.fn();
  renderAt(url, "/connect", <ConnectPage leave={leave} />);
  return leave;
};

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("ConnectPage", () => {
  it("names the client as plain text and what it will reach", async () => {
    fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, [REQUEST]: { body: view } });
    open();
    expect((await screen.findByRole("heading", { level: 1 })).textContent).toBe("Connect <b>Claude Code</b>");
    expect(screen.getByText(/sample-project · owner, firmware-tools · member/)).toBeTruthy();
    expect((screen.getByLabelText("Device name") as HTMLInputElement).value).toBe("dev-pc");
  });

  it("allows with the typed device name and hands the browser back to the client", async () => {
    const calls = fakeApi({
      "GET /api/v1/auth/session": { body: { user: me } }, [REQUEST]: { body: { ...view, suggested_device: null } },
      "POST /api/v1/connect/dhq_1/allow": { body: { redirect_to: back } },
    });
    const leave = open();
    const name = await screen.findByLabelText("Device name");
    expect(screen.getByRole("button", { name: /Allow/ }).hasAttribute("disabled")).toBe(true);
    fireEvent.change(name, { target: { value: "lab-laptop" } });
    fireEvent.click(screen.getByRole("button", { name: /Allow/ }));
    await waitFor(() => expect(leave).toHaveBeenCalledWith(back));
    expect(calls.find((c) => c.request.endsWith("/allow"))?.body).toEqual({ device_name: "lab-laptop" });
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("You can close this tab");
  });

  it("keeps the form open with the server's message when the name is refused", async () => {
    fakeApi({
      "GET /api/v1/auth/session": { body: { user: me } }, [REQUEST]: { body: view },
      "POST /api/v1/connect/dhq_1/allow": refusal(422, "invalid", "A device name has lowercase letters, digits and dashes."),
    });
    const leave = open();
    fireEvent.click(await screen.findByRole("button", { name: /Allow/ }));
    expect((await screen.findByRole("alert")).textContent).toContain("lowercase letters");
    expect(leave).not.toHaveBeenCalled();
  });

  it("denies and says nothing was granted", async () => {
    fakeApi({
      "GET /api/v1/auth/session": { body: { user: me } }, [REQUEST]: { body: view },
      "POST /api/v1/connect/dhq_1/deny": { body: { redirect_to: "http://localhost:53682/callback?error=access_denied" } },
    });
    const leave = open();
    fireEvent.click(await screen.findByRole("button", { name: "Deny" }));
    await waitFor(() => expect(leave).toHaveBeenCalledWith("http://localhost:53682/callback?error=access_denied"));
    expect(screen.getByText("Not connected")).toBeTruthy();
  });

  it("signs in in place, then asks", async () => {
    let session: Answer = { body: { user: null } };
    const calls = fakeApi({
      "GET /api/v1/auth/session": () => session, [REQUEST]: { body: view },
      "POST /api/v1/auth/login": () => { session = { body: { user: me } }; return { body: me }; },
    });
    open();
    fireEvent.change(await screen.findByLabelText("Email"), { target: { value: "an@example.com" } });
    expect(calls.some((c) => c.request === REQUEST)).toBe(false);
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "sample-password" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/ }));
    expect(await screen.findByLabelText("Device name")).toBeTruthy();
  });

  it("explains a request that is expired, used or missing", async () => {
    fakeApi({ "GET /api/v1/auth/session": { body: { user: me } }, [REQUEST]: refusal(404, "not_found", "No such request.") });
    open();
    expect(await screen.findByText("This link cannot connect anything")).toBeTruthy();
    cleanup();
    open("/connect");
    expect(await screen.findByText("This link cannot connect anything")).toBeTruthy();
  });
});
