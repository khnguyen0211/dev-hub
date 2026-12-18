// Sign-in page (mockup round 5): server messages, wrong password, rate limit, reveal, Caps Lock, defaults EN + system.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../lib/api";
import { I18nProvider, storedLang } from "../../lib/i18n";
import { storedTheme, ThemeProvider } from "../../lib/theme";
import { loginErrorText } from "./login-error-text";
import { LoginPage } from "./login-page";

const session = vi.hoisted(() => ({
  login: { mutate: vi.fn(), error: null as Error | null, isPending: false },
  landing: vi.fn(async (wanted: string) => wanted),
  ready: { isPending: false, isError: false, error: null as Error | null },
}));
vi.mock("../../api/use-session", () => ({
  useLogin: () => session.login,
  useReady: () => session.ready,
  useMeta: () => ({ data: { server_version: "0.1.0" } }),
}));

vi.mock("../../api/use-invitations", () => ({ useLanding: () => session.landing }));

function page(from?: string) {
  return render(
    <MemoryRouter initialEntries={[{ pathname: "/login", state: from ? { from } : null }]}>
      <ThemeProvider><I18nProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="*" element={<p>landed on the page asked for</p>} />
        </Routes>
      </I18nProvider></ThemeProvider>
    </MemoryRouter>,
  );
}

type Options = { onSuccess?: () => void; onError?: (error: Error) => void };
/** The mutation answers with `outcome` through the callbacks the page passes, as TanStack Query does. */
function answer(outcome: Error | "ok") {
  session.login.mutate = vi.fn((_body: unknown, options: Options) => {
    if (outcome === "ok") options.onSuccess?.();
    else options.onError?.(outcome);
  });
}

function signIn(password = "sample-password") {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "owner@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: /Sign in/ }));
}

beforeEach(() => {
  localStorage.clear();
  vi.stubGlobal("matchMedia", (query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} }));
  session.login = { mutate: vi.fn(), error: null, isPending: false };
  session.ready = { isPending: false, isError: false, error: null };
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("LoginPage", () => {
  it("sends the typed email and password and shows the server is ready", () => {
    page();
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "owner@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "sample-password" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/ }));
    expect(session.login.mutate.mock.calls[0]![0]).toEqual({ email: "owner@example.com", password: "sample-password" });
    expect(screen.getByText("server ready")).toBeTruthy();
    expect(screen.getByText("0.1.0")).toBeTruthy();
  });

  it("goes to the page asked for after signing in", async () => {
    answer("ok");
    page("/p/sample-project/files");
    signIn();
    expect(await screen.findByText("landed on the page asked for")).toBeTruthy();
    expect(session.landing).toHaveBeenCalledWith("/p/sample-project/files");
  });

  it("clears the password after a wrong password only", () => {
    answer(new ApiError(401, "unauthenticated", "The email or the password is wrong."));
    page();
    signIn();
    expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
    cleanup();
    answer(new ApiError(429, "rate_limited", "Too many failed sign-ins; wait five minutes and try again."));
    page();
    signIn();
    expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("sample-password");
  });

  it("shows the server's message for a wrong password and marks the field", () => {
    session.login.error = new ApiError(401, "unauthenticated", "The email or the password is wrong.");
    page();
    expect(screen.getByRole("alert").textContent).toContain("The email or the password is wrong.");
    expect(screen.getByLabelText("Password").getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(screen.getByLabelText("Password"));
  });

  it("shows a rate limit as a wait, not as a wrong password", () => {
    session.login.error = new ApiError(429, "rate_limited", "Too many failed sign-ins; wait five minutes and try again.");
    page();
    expect(screen.getByRole("status").textContent).toContain("wait five minutes");
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByLabelText("Password").getAttribute("aria-invalid")).toBeNull();
  });

  it("shows the busy state while signing in", () => {
    session.login.isPending = true;
    page();
    const button = screen.getByRole("button", { name: /Signing in/ });
    expect(button.hasAttribute("disabled")).toBe(true);
    expect(button.getAttribute("aria-busy")).toBe("true");
  });

  it("reveals the typed password and warns when Caps Lock is on", () => {
    page();
    const input = screen.getByLabelText("Password");
    const reveal = screen.getByRole("button", { name: "Show the typed text" });
    fireEvent.click(reveal);
    expect(input.getAttribute("type")).toBe("text");
    expect(reveal.getAttribute("aria-pressed")).toBe("true");
    fireEvent.keyDown(input, { key: "A", modifierCapsLock: true });
    expect(screen.getByText("Caps Lock is on")).toBeTruthy();
  });

  it("tells when the server is not ready", () => {
    session.ready = { isPending: false, isError: true, error: new Error("The database is not reachable.") };
    page();
    expect(screen.getByText("server not ready").getAttribute("title")).toBe("The database is not reachable.");
  });
});

describe("loginErrorText", () => {
  it("translates the known sign-in codes and keeps any other message", () => {
    const wrong = new ApiError(401, "unauthenticated", "The email or the password is wrong.");
    expect(loginErrorText(wrong, "en")).toBe("The email or the password is wrong.");
    expect(loginErrorText(wrong, "vi")).toBe("Email hoặc mật khẩu không đúng.");
    expect(loginErrorText(new ApiError(503, "unavailable", "The database is not reachable."), "vi")).toBe("The database is not reachable.");
  });
});

describe("defaults", () => {
  it("are English and the system theme until the user picks", () => {
    expect(storedLang()).toBe("en");
    expect(storedTheme()).toBe("system");
    localStorage.setItem("dh-lang", "vi");
    localStorage.setItem("dh-theme", "dark");
    expect(storedLang()).toBe("vi");
    expect(storedTheme()).toBe("dark");
  });
});
