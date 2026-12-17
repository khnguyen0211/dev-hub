// Keyboard key hint, e.g. <Kbd>Ctrl K</Kbd>.
import type { ReactNode } from "react";

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd>{children}</kbd>;
}
