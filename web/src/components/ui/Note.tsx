// Inline notice: info (ink), wait (amber) or fail (red), with an icon. Mockup `.note`.
import type { ReactNode } from "react";
import { Icon } from "./Icon";

export function Note({ tone = "info", children }: { tone?: "info" | "wait" | "fail"; children: ReactNode }) {
  const icon = tone === "fail" ? "alert" : tone === "wait" ? "alert" : "info";
  return (
    <div className={tone === "info" ? "note" : `note ${tone}`} role={tone === "fail" ? "alert" : "status"}>
      <Icon name={icon} small />
      <div className="grow">{children}</div>
    </div>
  );
}
