// Modal dialog (Radix): focus trapped, Escape closes, title required. Mockup `.overlay`, `.dialog`.
// A press on a toast is not "outside": it must not close a dialog that holds a link shown only once (plan 008).
import { Dialog as D } from "radix-ui";
import type { ReactNode } from "react";
import { Icon } from "./Icon";

export function Dialog({ open, onOpenChange, title, description, children, footer }: {
  open: boolean; onOpenChange: (open: boolean) => void; title: string; description?: string;
  children: ReactNode; footer?: ReactNode;
}) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="overlay">
          <D.Content className="dialog" aria-describedby={description ? undefined : undefined}
            onInteractOutside={(event) => { if ((event.target as Element | null)?.closest?.(".toasts")) event.preventDefault(); }}>
            <div className="panel-h">
              <D.Title asChild><h2>{title}</h2></D.Title>
              <div className="grow" />
              <D.Close className="btn ghost icon-only sm" aria-label="Close"><Icon name="x" small /></D.Close>
            </div>
            {description ? <D.Description className="panel-b muted small" style={{ paddingBottom: 0 }}>{description}</D.Description>
              : <D.Description className="sr">{title}</D.Description>}
            {children ? <div className="panel-b col" style={{ gap: 12 }}>{children}</div> : <div style={{ height: 14 }} />}
            {footer && <div className="foot">{footer}</div>}
          </D.Content>
        </D.Overlay>
      </D.Portal>
    </D.Root>
  );
}
