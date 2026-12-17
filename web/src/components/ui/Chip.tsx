// Chip: short status text plus an optional coloured square; colour is never the only signal. Mockup `.chip`.
import type { ReactNode } from "react";

export type ChipTone = "plain" | "pass" | "fail" | "wait" | "dev" | "test" | "ink";

export function Chip({ tone = "plain", square, mono, title, children }: {
  tone?: ChipTone; square?: boolean; mono?: boolean; title?: string; children: ReactNode;
}) {
  const classes = ["chip", tone !== "plain" ? tone : "plain", square && "sq", mono && "mono"].filter(Boolean).join(" ");
  return <span className={classes} title={title}>{children}</span>;
}

/** The chip for a run status, so every screen shows pass, fail and unknown the same way. */
export function StatusChip({ status, label }: { status: string; label: string }) {
  const tone: ChipTone = status === "pass" ? "pass" : status === "fail" ? "fail" : "wait";
  return <Chip tone={tone} square>{label}</Chip>;
}
