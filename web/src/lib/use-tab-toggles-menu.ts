// The Tab key opens and closes the left menu for someone who works with the mouse (owner, 2026-12-20). Tab is also
// how a keyboard user moves between controls, so it keeps that job unless the last thing the person did was a click:
// any other key press (arrows, Enter, typing) or a fresh page means keyboard mode, where Tab moves focus as usual.
// Never in a text field, a dialog or a menu, never with a modifier, and not on a narrow screen (the menu is a drawer).
import { useEffect, useRef } from "react";

const MODIFIER_KEYS = new Set(["Shift", "Control", "Alt", "Meta", "CapsLock"]);
const TYPING = "input, textarea, select, [contenteditable='true'], [role='dialog'], [role='menu']";

export function useTabTogglesMenu(toggle: () => void) {
  const latest = useRef(toggle);
  useEffect(() => { latest.current = toggle; });
  useEffect(() => {
    let pointer = false;
    const onPointer = () => { pointer = true; };
    const onKey = (e: KeyboardEvent) => {
      if (MODIFIER_KEYS.has(e.key)) return;
      if (e.key !== "Tab") { pointer = false; return; }
      if (!pointer || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented) return;
      if (window.matchMedia("(max-width: 760px)").matches) return;
      const target = e.target instanceof Element ? e.target : null;
      if (target?.closest(TYPING) || document.querySelector("[role='dialog']")) return;
      e.preventDefault();
      latest.current();
    };
    window.addEventListener("pointerdown", onPointer, true);
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("pointerdown", onPointer, true);
      window.removeEventListener("keydown", onKey);
    };
  }, []);
}
