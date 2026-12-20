// Tab opens and closes the menu only for someone using the mouse; a keyboard user keeps Tab for moving focus.
import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useTabTogglesMenu } from "./use-tab-toggles-menu";

function Host({ toggle }: { toggle: () => void }) {
  useTabTogglesMenu(toggle);
  return <div><input aria-label="field" /><button>b</button></div>;
}

beforeEach(() => { vi.stubGlobal("matchMedia", (q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {} })); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("useTabTogglesMenu", () => {
  it("leaves Tab alone until the person has used the mouse", () => {
    const toggle = vi.fn();
    render(<Host toggle={toggle} />);
    expect(fireEvent.keyDown(document.body, { key: "Tab" })).toBe(true); // not prevented: focus moves as usual
    expect(toggle).not.toHaveBeenCalled();
  });

  it("toggles after a click, and keeps toggling while the mouse is the last input", () => {
    const toggle = vi.fn();
    render(<Host toggle={toggle} />);
    fireEvent.pointerDown(document.body);
    expect(fireEvent.keyDown(document.body, { key: "Tab" })).toBe(false); // prevented
    fireEvent.keyDown(document.body, { key: "Tab" });
    expect(toggle).toHaveBeenCalledTimes(2);
  });

  it("goes back to moving focus after another key, Shift+Tab, a text field or a dialog", () => {
    const toggle = vi.fn();
    const { getByLabelText } = render(<Host toggle={toggle} />);
    fireEvent.pointerDown(document.body);
    fireEvent.keyDown(document.body, { key: "Tab", shiftKey: true });
    fireEvent.keyDown(getByLabelText("field"), { key: "Tab" });
    expect(toggle).not.toHaveBeenCalled();
    fireEvent.keyDown(document.body, { key: "ArrowDown" });
    fireEvent.keyDown(document.body, { key: "Tab" });
    expect(toggle).not.toHaveBeenCalled(); // keyboard mode until the next click
    fireEvent.pointerDown(document.body);
    const dialog = document.createElement("div");
    dialog.setAttribute("role", "dialog");
    document.body.append(dialog);
    fireEvent.keyDown(document.body, { key: "Tab" });
    dialog.remove();
    expect(toggle).not.toHaveBeenCalled();
  });
});
