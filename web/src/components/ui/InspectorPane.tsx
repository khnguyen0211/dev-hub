// Right-hand details pane of the IDE pages (Files, Builds, Runs). It shows the selected item and closes with its X.
// Closing is per selection (`useInspector`): choosing another item opens it again, and "View details" in the context
// menu brings it back for the same item. The page marks its grid `no-inspector` while it is closed.
import { useCallback, useState, type ReactNode } from "react";
import { useT } from "../../lib/i18n";
import { IconButton } from "./IconButton";

/** `selection` identifies what the pane describes (a path, a version, a run number); undefined when nothing is. */
export function useInspector(selection: string | undefined) {
  const key = selection ?? "";
  const [state, setState] = useState({ key, dismissed: false });
  // Choosing another item (even one closed before) opens the pane: adjust the state while rendering, not in an effect.
  if (state.key !== key) setState({ key, dismissed: false });
  const close = useCallback(() => setState({ key, dismissed: true }), [key]);
  const show = useCallback(() => setState({ key, dismissed: false }), [key]);
  return { open: state.key !== key || !state.dismissed, close, show };
}

export function InspectorPane({ open, onClose, children }: { open: boolean; onClose: () => void; children: ReactNode }) {
  const t = useT();
  if (!open) return null;
  return (
    <section className="inspector" aria-label={t("Details", "Chi tiết")}>
      <div className="pane-h inspector-h">
        <span className="lbl">{t("Details", "Chi tiết")}</span>
        <span className="grow" />
        <IconButton icon="x" variant="ghost" className="sm" label={t("Close details", "Đóng chi tiết")} onClick={onClose} />
      </div>
      <div className="scroll">{children}</div>
    </section>
  );
}
