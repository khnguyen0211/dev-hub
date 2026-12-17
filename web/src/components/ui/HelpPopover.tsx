// "?" button that opens an explanation (Radix popover), as in the mockup panels. Mockup `.help`, `.pop`.
import { Popover } from "radix-ui";
import type { ReactNode } from "react";
import { Icon } from "./Icon";

export function HelpPopover({ title, children, label = "Help" }: { title: string; children: ReactNode; label?: string }) {
  return (
    <Popover.Root>
      <Popover.Trigger className="help" aria-label={label}>
        <Icon name="help" small />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content className="pop" sideOffset={6} align="start" style={{ position: "relative" }}>
          <h3 style={{ marginBottom: 6 }}>{title}</h3>
          <div className="small muted">{children}</div>
          <Popover.Close className="btn ghost icon-only sm x" aria-label="Close">
            <Icon name="x" small />
          </Popover.Close>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
