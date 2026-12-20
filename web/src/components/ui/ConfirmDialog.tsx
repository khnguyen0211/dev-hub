// Asks before an action that cannot be undone or that the user may have clicked by mistake (delete, sign out). The
// server's refusal, if any, shows inside the dialog with its fix; the dialog closes only when the action worked.
import { useT } from "../../lib/i18n";
import { Button } from "./Button";
import { Dialog } from "./Dialog";
import { ErrorText } from "./ErrorText";
import type { IconName } from "./Icon";

export function ConfirmDialog({ open, onOpenChange, title, description, confirmLabel, pendingLabel, cancelLabel, icon, danger = false, pending, error, onConfirm }: {
  open: boolean; onOpenChange: (open: boolean) => void; title: string; description: string;
  confirmLabel: string; pendingLabel?: string; cancelLabel?: string; icon?: IconName; danger?: boolean; pending?: boolean; error?: Error | null;
  onConfirm: () => void;
}) {
  const t = useT();
  return (
    <Dialog open={open} onOpenChange={(next) => { if (!pending) onOpenChange(next); }} title={title} description={description}
      footer={<>
        <Button variant="ghost" disabled={pending} onClick={() => onOpenChange(false)}>{cancelLabel ?? t("Cancel", "Huỷ")}</Button>
        <Button variant={danger ? "danger" : "ink"} className={danger ? "danger-solid" : undefined} icon={icon} disabled={pending} onClick={onConfirm}>
          {pending ? (pendingLabel ?? confirmLabel) : confirmLabel}
        </Button>
      </>}>
      {error ? <span className="err" role="alert"><ErrorText error={error} /></span> : null}
    </Dialog>
  );
}
