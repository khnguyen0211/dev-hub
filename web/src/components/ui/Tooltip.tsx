// Tooltip on hover and focus (Radix), styled as the mockup `.tip`: square, dark, no bounce.
import { Tooltip as T } from "radix-ui";
import type { ReactNode } from "react";

export function Tooltip({ content, children }: { content: ReactNode; children: ReactNode }) {
  return (
    <T.Provider delayDuration={250}>
      <T.Root>
        <T.Trigger asChild>{children}</T.Trigger>
        <T.Portal>
          <T.Content className="tip show" sideOffset={6}>{content}</T.Content>
        </T.Portal>
      </T.Root>
    </T.Provider>
  );
}
