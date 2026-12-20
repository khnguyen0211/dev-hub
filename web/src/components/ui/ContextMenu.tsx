// A menu at the pointer (right click) or at an element (Shift+F10, the menu key): Radix DropdownMenu anchored to an
// invisible point, so it has the keyboard handling (arrows, Escape, type-ahead) and focus return for free. One menu
// per list: the list keeps the target, `entries(target)` says what the menu holds.
import { DropdownMenu as M } from "radix-ui";
import { useCallback, useState, type MouseEvent as ReactMouse } from "react";
import { Icon, type IconName } from "./Icon";

export type MenuEntry =
  | { key: string; label: string; icon?: IconName; danger?: boolean; disabled?: boolean; hint?: string; onSelect: () => void }
  | { key: string; separator: true };

type Open<T> = { x: number; y: number; target: T };

export function useContextMenu<T>() {
  const [open, setOpen] = useState<Open<T> | null>(null);
  const show = useCallback((e: Pick<ReactMouse, "clientX" | "clientY" | "preventDefault">, target: T) => {
    e.preventDefault();
    setOpen({ x: e.clientX, y: e.clientY, target });
  }, []);
  /** From the keyboard: just under the element, a little in. */
  const showAt = useCallback((el: Element, target: T) => {
    const box = el.getBoundingClientRect();
    setOpen({ x: box.left + 24, y: box.bottom - 4, target });
  }, []);
  const close = useCallback(() => setOpen(null), []);
  return { open, show, showAt, close };
}

export function ContextMenu<T>({ menu, entries }: { menu: ReturnType<typeof useContextMenu<T>>; entries: (target: T) => MenuEntry[] }) {
  const { open, close } = menu;
  const list = open ? entries(open.target) : [];
  return (
    <M.Root open={open !== null && list.length > 0} onOpenChange={(next) => { if (!next) close(); }} modal={false}>
      <M.Trigger asChild>
        <span aria-hidden="true" style={{ position: "fixed", left: open?.x ?? -9, top: open?.y ?? -9, width: 0, height: 0 }} />
      </M.Trigger>
      <M.Portal>
        <M.Content className="menu" align="start" side="bottom" sideOffset={2} collisionPadding={8}
          onCloseAutoFocus={(e) => e.preventDefault()}>
          {list.map((entry) => "separator" in entry
            ? <M.Separator key={entry.key} className="menu-sep" />
            : (
              <M.Item key={entry.key} className={entry.danger ? "menu-item danger" : "menu-item"} disabled={entry.disabled}
                onSelect={entry.onSelect}>
                {entry.icon ? <Icon name={entry.icon} small /> : <span className="menu-gap" />}
                <span className="grow">{entry.label}</span>
                {entry.hint && <span className="menu-hint">{entry.hint}</span>}
              </M.Item>
            ))}
        </M.Content>
      </M.Portal>
    </M.Root>
  );
}
