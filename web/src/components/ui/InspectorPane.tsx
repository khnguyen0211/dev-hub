// Right-hand details pane of the IDE pages (Files, Builds, Runs). It can be collapsed to a slim strip to give the
// viewer the room; the choice is kept across pages and reloads. The grid column follows through `:has()` in
// components-layout.css, so a page only swaps its `<section className="inspector">` for this component.
import type { ReactNode } from "react";
import { useT } from "../../lib/i18n";
import { usePersistentFlag } from "../../lib/use-persistent-flag";
import { IconButton } from "./IconButton";

export function InspectorPane({ children }: { children: ReactNode }) {
  const t = useT();
  const [collapsed, setCollapsed] = usePersistentFlag("dh-inspector-collapsed", false);
  const label = t("Details", "Chi tiết");
  if (collapsed) {
    return (
      <section className="inspector collapsed" aria-label={label}>
        <IconButton icon="panelRight" variant="ghost" label={t("Show details", "Hiện chi tiết")} onClick={() => setCollapsed(false)} />
        <span className="lbl vert" aria-hidden="true">{label}</span>
      </section>
    );
  }
  return (
    <section className="inspector" aria-label={label}>
      <div className="pane-h inspector-h">
        <span className="lbl">{label}</span>
        <span className="grow" />
        <IconButton icon="panelRight" variant="ghost" className="sm" label={t("Hide details", "Ẩn chi tiết")} onClick={() => setCollapsed(true)} />
      </div>
      <div className="scroll">{children}</div>
    </section>
  );
}
