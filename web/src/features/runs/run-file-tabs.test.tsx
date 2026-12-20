// Closable file tabs of a run: the X, middle click and Delete close; right click offers pin and the close commands.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../../lib/i18n";
import { RunFileTabs } from "./run-file-tabs";

afterEach(cleanup);
const files = [{ name: "a.log", error_count: 0 }, { name: "b.log", error_count: 3 }, { name: "c.log", error_count: 0 }];

function setup(pinned: string[] = []) {
  const commands = { onSelect: vi.fn(), onClose: vi.fn(), onCloseOthers: vi.fn(), onCloseRight: vi.fn(), onCloseAll: vi.fn(), onTogglePin: vi.fn() };
  render(<I18nProvider lang="en"><RunFileTabs files={files} active="b.log" pinned={pinned} commands={commands} /></I18nProvider>);
  return commands;
}

describe("RunFileTabs", () => {
  it("marks the active tab and shows the error count", () => {
    setup();
    expect(screen.getByRole("tab", { name: /b\.log/ }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByRole("tab", { name: /a\.log/ }).getAttribute("aria-selected")).toBe("false");
    expect(screen.getByText("3")).toBeTruthy();
  });

  it("selects on click and closes with the X, Delete and middle click", () => {
    const c = setup();
    fireEvent.click(screen.getByRole("tab", { name: /a\.log/ }));
    expect(c.onSelect).toHaveBeenCalledWith("a.log");
    fireEvent.click(screen.getByRole("button", { name: "Close a.log" }));
    fireEvent.keyDown(screen.getByRole("tab", { name: /b\.log/ }), { key: "Delete" });
    fireEvent(screen.getByRole("tab", { name: /a\.log/ }).parentElement!, new MouseEvent("auxclick", { bubbles: true, button: 1 }));
    expect(c.onClose.mock.calls.map((call) => call[0])).toEqual(["a.log", "b.log", "a.log"]);
  });

  it("a pinned tab shows an unpin button instead of the X", () => {
    const c = setup(["a.log"]);
    expect(screen.queryByRole("button", { name: "Close a.log" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Unpin a.log" }));
    expect(c.onTogglePin).toHaveBeenCalledWith("a.log");
  });

  it("offers pin and the close commands on right click", async () => {
    const c = setup();
    fireEvent.contextMenu(screen.getByRole("tab", { name: /a\.log/ }));
    fireEvent.click(await screen.findByRole("menuitem", { name: /Close others/ }));
    expect(c.onCloseOthers).toHaveBeenCalledWith("a.log");
    fireEvent.contextMenu(screen.getByRole("tab", { name: /b\.log/ }));
    fireEvent.click(await screen.findByRole("menuitem", { name: /Pin tab/ }));
    expect(c.onTogglePin).toHaveBeenCalledWith("b.log");
  });
});
