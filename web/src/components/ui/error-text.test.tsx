// The words of a failure (ADR 0014): cause, "Fix:", code and problems from a 0.3.0 server; the message of an older one.
import { cleanup, render as rtlRender, screen } from "@testing-library/react";
import type { ReactElement } from "react";
import { afterEach, describe, expect, it } from "vitest";
import { ApiError } from "../../lib/api";
import { I18nProvider } from "../../lib/i18n";
import { ErrorState } from "./ErrorState";
import { ErrorText } from "./ErrorText";

afterEach(cleanup);

const render = (ui: ReactElement, lang: "en" | "vi" = "en") => rtlRender(<I18nProvider lang={lang}>{ui}</I18nProvider>);

const refused = new ApiError(
  422,
  "push_refused",
  "The push was refused as a whole; nothing was taken: 2 problem(s). Fix each problem as its line says.",
  {
    problems: [
      { path: "tmp/x.md", code: "outside_structure", message: "Folder tmp/ does not exist.", fix: "Ask an owner." },
      { path: "knowledge/r.log", code: "type_not_allowed", message: "Folder knowledge/ takes only .md.", fix: "Use .md." },
    ],
  },
  "The push was refused as a whole; nothing was taken: 2 problem(s).",
  "Fix each problem as its line says.",
);

describe("ApiError", () => {
  it("keeps cause, fix and problems, and finds the problem of a field by path or by where", () => {
    expect(refused.cause).toBe("The push was refused as a whole; nothing was taken: 2 problem(s).");
    expect(refused.fix).toBe("Fix each problem as its line says.");
    expect(refused.problemAt("knowledge/r.log")?.code).toBe("type_not_allowed");
    const old = new ApiError(422, "invalid_input", "Bad.", { problems: [{ where: "body.name", message: "required" }] });
    expect(old.cause).toBe("Bad.");
    expect(old.fix).toBeUndefined();
    expect(old.problemAt("body.name")?.message).toBe("required");
  });
});

describe("ErrorText", () => {
  it("shows the cause, the fix and every problem with its own fix", () => {
    render(<ErrorText error={refused} />);
    expect(screen.getByText(refused.cause)).toBeTruthy();
    expect(screen.getByText("Fix:").parentElement!.textContent).toBe("Fix: Fix each problem as its line says.");
    const items = screen.getAllByRole("listitem").map((li) => li.textContent);
    expect(items).toEqual([
      "tmp/x.md [outside_structure] Folder tmp/ does not exist. Fix: Ask an owner.",
      "knowledge/r.log [type_not_allowed] Folder knowledge/ takes only .md. Fix: Use .md.",
    ]);
  });

  it("does not repeat the one problem that is the error itself", () => {
    const one = { path: "Logs", code: "folder_exists", message: "Folder Logs/ exists already.", fix: "Use it." };
    render(<ErrorText error={new ApiError(409, "conflict", "x", { problems: [one] }, one.message, one.fix)} />);
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
    expect(screen.getByText("Folder Logs/ exists already.")).toBeTruthy();
  });

  it("caps the list at twenty and counts the rest", () => {
    const problems = Array.from({ length: 23 }, (_, i) => ({ path: `p${i}`, code: "c", message: "m", fix: "f" }));
    render(<ErrorText error={new ApiError(422, "push_refused", "x", { problems }, "Refused.", "Fix.")} />);
    expect(screen.getAllByRole("listitem")).toHaveLength(20);
    expect(screen.getByText("… and 3 more")).toBeTruthy();
  });

  it("shows the message of an older server and of a network failure", () => {
    render(<ErrorText error={new ApiError(403, "forbidden", "Only an owner may do this.")} />);
    expect(screen.getByText("Only an owner may do this.")).toBeTruthy();
    expect(screen.queryByText("Fix:")).toBeNull();
    cleanup();
    render(<ErrorText error={new TypeError("Failed to fetch")} />);
    expect(screen.getByText("Failed to fetch")).toBeTruthy();
  });
});

describe("ErrorText in Vietnamese", () => {
  it("labels the fix in the viewer's language and keeps the server's words", () => {
    render(<ErrorText error={new ApiError(409, "conflict", "m", {}, "Folder Logs/ exists already.", "Use it.")} />, "vi");
    expect(screen.getByText("Cách sửa:").parentElement!.textContent).toBe("Cách sửa: Use it.");
  });
});

describe("ErrorState", () => {
  it("shows the cause with its code, the fix, and a retry", () => {
    render(<ErrorState error={new ApiError(404, "not_found", "m", {}, "No such project.", "Use one list_projects shows.")} onRetry={() => {}} />);
    expect(screen.getByRole("alert").textContent).toContain("No such project. · not_found");
    expect(screen.getByRole("alert").textContent).toContain("Fix: Use one list_projects shows.");
    expect(screen.getByRole("button", { name: "Retry" })).toBeTruthy();
  });
});
