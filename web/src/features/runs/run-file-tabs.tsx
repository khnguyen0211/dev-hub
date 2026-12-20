// The open files of a run as tabs. Click opens, X (or middle click, or Delete) closes; right click gives Pin, Close,
// Close others, Close to the right and Close all (pinned tabs stay). The bar has no scroll bar: the wheel and the
// selected tab move it (a visible bar on a strip this thin looked wrong). The file list in the details pane and
// the tree open more tabs.
import { useEffect, useRef } from "react";
import { ContextMenu, useContextMenu, type MenuEntry } from "../../components/ui/ContextMenu";
import { Icon } from "../../components/ui/Icon";
import { useT } from "../../lib/i18n";

export type TabFile = { name: string; error_count: number };
export type TabCommands = {
  onSelect: (name: string) => void; onClose: (name: string) => void; onCloseOthers: (name: string) => void;
  onCloseRight: (name: string) => void; onCloseAll: () => void; onTogglePin: (name: string) => void;
};

export function RunFileTabs({ files, active, pinned, commands }: {
  files: TabFile[]; active?: string; pinned: string[]; commands: TabCommands;
}) {
  const t = useT();
  const bar = useRef<HTMLDivElement>(null);
  const menu = useContextMenu<string>();
  useEffect(() => {
    // Not scrollIntoView: it would also scroll the page ancestors; only this bar moves.
    const el = bar.current?.querySelector<HTMLElement>('[aria-selected="true"]')?.parentElement;
    const box = bar.current;
    if (!el || !box) return;
    if (el.offsetLeft < box.scrollLeft) box.scrollLeft = el.offsetLeft;
    else if (el.offsetLeft + el.offsetWidth > box.scrollLeft + box.clientWidth) box.scrollLeft = el.offsetLeft + el.offsetWidth - box.clientWidth;
  }, [active, files.length]);
  useEffect(() => {
    // The wheel scrolls the strip sideways (a listener, not onWheel: React's is passive and cannot prevent the page).
    const box = bar.current;
    if (!box) return;
    const onWheel = (e: WheelEvent) => {
      if (box.scrollWidth <= box.clientWidth || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
      e.preventDefault();
      box.scrollLeft += e.deltaY;
    };
    box.addEventListener("wheel", onWheel, { passive: false });
    return () => box.removeEventListener("wheel", onWheel);
  }, []);

  const entries = (name: string): MenuEntry[] => {
    const isPinned = pinned.includes(name);
    const last = files[files.length - 1]?.name === name;
    return [
      { key: "pin", label: isPinned ? t("Unpin tab", "Bỏ ghim tab") : t("Pin tab", "Ghim tab"), icon: "pin", onSelect: () => commands.onTogglePin(name) },
      { key: "s1", separator: true },
      { key: "close", label: t("Close", "Đóng"), icon: "x", disabled: isPinned, hint: isPinned ? t("pinned", "đã ghim") : undefined, onSelect: () => commands.onClose(name) },
      { key: "others", label: t("Close others", "Đóng các tab khác"), disabled: files.length < 2, onSelect: () => commands.onCloseOthers(name) },
      { key: "right", label: t("Close to the right", "Đóng các tab bên phải"), disabled: last, onSelect: () => commands.onCloseRight(name) },
      { key: "all", label: t("Close all", "Đóng tất cả"), onSelect: commands.onCloseAll },
      { key: "s2", separator: true },
      { key: "copy", label: t("Copy file name", "Sao chép tên tệp"), icon: "copy", onSelect: () => void navigator.clipboard?.writeText(name) },
    ];
  };

  return (
    <>
      <div className="ftabs" role="tablist" aria-label={t("Run files", "Tệp của run")} ref={bar}>
        {files.map((f) => {
          const isPinned = pinned.includes(f.name);
          return (
            <div key={f.name} className={["ftab", f.name === active && "on", isPinned && "pinned"].filter(Boolean).join(" ")} role="presentation"
              onContextMenu={(e) => menu.show(e, f.name)}
              onAuxClick={(e) => { if (e.button === 1) { e.preventDefault(); commands.onClose(f.name); } }}>
              <button type="button" role="tab" aria-selected={f.name === active} title={f.name} className="ftab-main"
                onClick={() => commands.onSelect(f.name)}
                onKeyDown={(e) => {
                  if (e.key === "Delete") commands.onClose(f.name);
                  if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) { e.preventDefault(); menu.showAt(e.currentTarget, f.name); }
                }}>
                <i className="t" /><span className="ftab-name">{f.name}</span>
                {f.error_count > 0 && <span className="ftab-err">{f.error_count}</span>}
              </button>
              {isPinned
                ? <button type="button" className="ftab-x pin" tabIndex={-1} aria-label={t(`Unpin ${f.name}`, `Bỏ ghim ${f.name}`)}
                    title={t("Unpin tab", "Bỏ ghim tab")} onClick={() => commands.onTogglePin(f.name)}><Icon name="pin" small /></button>
                : <button type="button" className="ftab-x" tabIndex={-1} aria-label={t(`Close ${f.name}`, `Đóng ${f.name}`)}
                    title={t("Close tab", "Đóng tab")} onClick={() => commands.onClose(f.name)}><Icon name="x" small /></button>}
            </div>
          );
        })}
      </div>
      <ContextMenu menu={menu} entries={entries} />
    </>
  );
}
