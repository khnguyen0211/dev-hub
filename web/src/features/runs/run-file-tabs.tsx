// The open files of a run as tabs. Every tab can be closed (its X, middle click, or Delete on the focused tab); the
// files stay listed in the details pane, where a click opens one again. The bar scrolls sideways instead of cutting
// tabs off, and keeps the selected tab in view.
import { useEffect, useRef } from "react";
import { useT } from "../../lib/i18n";
import { Icon } from "../../components/ui/Icon";

export type TabFile = { name: string; error_count: number };

export function RunFileTabs({ files, active, onSelect, onClose }: {
  files: TabFile[]; active?: string; onSelect: (name: string) => void; onClose: (name: string) => void;
}) {
  const t = useT();
  const bar = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // Not scrollIntoView: it would also scroll the page ancestors; only this bar moves.
    const el = bar.current?.querySelector<HTMLElement>('[aria-selected="true"]');
    const box = bar.current;
    if (!el || !box) return;
    if (el.offsetLeft < box.scrollLeft) box.scrollLeft = el.offsetLeft;
    else if (el.offsetLeft + el.offsetWidth > box.scrollLeft + box.clientWidth) box.scrollLeft = el.offsetLeft + el.offsetWidth - box.clientWidth;
  }, [active, files.length]);
  return (
    <div className="ftabs" role="tablist" aria-label={t("Run files", "Tệp của run")} ref={bar}>
      {files.map((f) => (
        <div key={f.name} className={f.name === active ? "ftab on" : "ftab"} role="presentation"
          onAuxClick={(e) => { if (e.button === 1) { e.preventDefault(); onClose(f.name); } }}>
          <button type="button" role="tab" aria-selected={f.name === active} title={f.name} className="ftab-main"
            onClick={() => onSelect(f.name)}
            onKeyDown={(e) => { if (e.key === "Delete") onClose(f.name); }}>
            <i className="t" /><span className="ftab-name">{f.name}</span>
            {f.error_count > 0 && <span className="ftab-err">{f.error_count}</span>}
          </button>
          <button type="button" className="ftab-x" tabIndex={-1} aria-label={t(`Close ${f.name}`, `Đóng ${f.name}`)} title={t("Close tab", "Đóng tab")}
            onClick={() => onClose(f.name)}>
            <Icon name="x" small />
          </button>
        </div>
      ))}
    </div>
  );
}
