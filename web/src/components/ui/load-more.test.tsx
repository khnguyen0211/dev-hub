// LoadMore: absent when everything is loaded, busy while a page loads, the server's words when it failed, usable by keyboard.
import { cleanup, fireEvent, render as rtlRender, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../lib/api";
import { I18nProvider } from "../../lib/i18n";
import { LoadMore } from "./LoadMore";

afterEach(cleanup);

const show = (props: Partial<Parameters<typeof LoadMore>[0]> = {}, lang: "en" | "vi" = "en") => {
  const onLoad = vi.fn();
  const { container } = rtlRender(<I18nProvider lang={lang}>
    <LoadMore hasMore pending={false} error={null} label="Load older runs" onLoad={onLoad} {...props} /></I18nProvider>);
  return { onLoad, container };
};

describe("LoadMore", () => {
  it("is not there when every row is loaded", () => {
    expect(show({ hasMore: false }).container.innerHTML).toBe("");
  });

  it("loads on a press, and is a real button that takes the focus", () => {
    const { onLoad } = show();
    const button = screen.getByRole("button", { name: "Load older runs" });
    expect((button as HTMLButtonElement).type).toBe("button"); // Enter and Space press it: the browser's own behaviour
    button.focus();
    expect(document.activeElement).toBe(button);
    fireEvent.click(button);
    expect(onLoad).toHaveBeenCalledTimes(1);
  });

  it("says it is loading and cannot be pressed twice", () => {
    const { onLoad } = show({ pending: true });
    const button = screen.getByRole("button", { name: "Loading…" });
    expect((button as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(button);
    expect(onLoad).not.toHaveBeenCalled();
    cleanup();
    show({ pending: true }, "vi");
    expect(screen.getByRole("button", { name: "Đang tải…" })).toBeTruthy();
  });

  it("shows the cause and the fix above the button, which tries again", () => {
    const { onLoad } = show({ error: new ApiError(503, "unavailable", "m", {}, "The database is away.", "Try again.") });
    const alert = screen.getByRole("alert");
    expect(alert.textContent).toBe("The database is away.Fix: Try again.");
    const button = screen.getByRole("button", { name: "Load older runs" });
    expect(alert.compareDocumentPosition(button) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    fireEvent.click(button);
    expect(onLoad).toHaveBeenCalledTimes(1);
  });
});
