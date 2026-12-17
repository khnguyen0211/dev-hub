// Key–value list for details panes. Mockup `.kv`.
import type { ReactNode } from "react";

export function KeyValue({ items, tight }: { items: [ReactNode, ReactNode][]; tight?: boolean }) {
  return (
    <dl className={tight ? "kv tight" : "kv"}>
      {items.map(([key, value], index) => (
        <div key={index} style={{ display: "contents" }}>
          <dt>{key}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
