// The chain commit → revision → build → run as joined chips; each link may navigate. Mockup `.lineage`.
import type { ReactNode } from "react";

export type LineageLink = { kind: string; value: ReactNode; onClick?: () => void; title?: string };

/** A build version may have 64 characters: a value that long is cut (long-names.css), whole on hover. */
const isLong = (link: LineageLink) => typeof link.value === "string" && link.value.length > 16;
const titleOf = (link: LineageLink) => link.title ?? (isLong(link) ? String(link.value) : undefined);

export function LineageChip({ links }: { links: LineageLink[] }) {
  return (
    <span className="lineage">
      {links.map((link, index) =>
        link.onClick ? (
          <button key={index} type="button" className={isLong(link) ? "cut" : undefined} onClick={link.onClick} title={titleOf(link)}>
            <span className="k">{link.kind}</span><span className="ellip">{link.value}</span>
          </button>
        ) : (
          <span key={index} className={isLong(link) ? "cut" : undefined} title={titleOf(link)}><span className="k">{link.kind}</span><span className="ellip">{link.value}</span></span>
        ),
      )}
    </span>
  );
}
