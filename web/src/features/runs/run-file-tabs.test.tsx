// Closable file tabs of a run: the X, middle click and Delete close; the selected tab is the one reported active.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../../lib/i18n";
import { RunFileTabs } from "./run-file-tabs";

afterEach(cleanup);
const files = [{ name: "a.log", error_count: 0 }, { name: "b.log", error_count: 3 }];

function setup() {
  const onSelect = vi.fn();
  const onClose = vi.fn();
  render(<I18nProvider lang="en"><RunFileTabs files={files} active="b.log" onSelect={onSelect} onClose={onClose} /></I18nProvider>);
  return { onSelect, onClose };
}

describe("RunFileTabs", () => {
  it("marks the active tab and shows the error count", () => {
    setup();
    expect(screen.getByRole("tab", { name: /b\.log/ }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByRole("tab", { name: /a\.log/ }).getAttribute("aria-selected")).toBe("false");
    expect(screen.getByText("3")).toBeTruthy();
  });

  it("selects on click and closes with the X, Delete and middle click", () => {
    const { onSelect, onClose } = setup();
    fireEvent.click(screen.getByRole("tab", { name: /a\.log/ }));
    expect(onSelect).toHaveBeenCalledWith("a.log");
    fireEvent.click(screen.getByRole("button", { name: "Close a.log" }));
    fireEvent.keyDown(screen.getByRole("tab", { name: /b\.log/ }), { key: "Delete" });
    fireEvent(screen.getByRole("tab", { name: /a\.log/ }).parentElement!, new MouseEvent("auxclick", { bubbles: true, button: 1 }));
    expect(onClose.mock.calls.map((c) => c[0])).toEqual(["a.log", "b.log", "a.log"]);
  });
});
