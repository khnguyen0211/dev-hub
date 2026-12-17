// The chain commit → revision → build → run as joined chips; each link may navigate. Mockup `.lineage`.
import type { ReactNode } from "react";

export type LineageLink = { kind: string; value: ReactNode; onClick?: () => void; title?: string };

export function LineageChip({ links }: { links: LineageLink[] }) {
  return (
    <span className="lineage">
      {links.map((link, index) =>
        link.onClick ? (
          <button key={index} type="button" onClick={link.onClick} title={link.title}>
            <span className="k">{link.kind}</span>{link.value}
          </button>
        ) : (
          <span key={index} title={link.title}><span className="k">{link.kind}</span>{link.value}</span>
        ),
      )}
    </span>
  );
}
