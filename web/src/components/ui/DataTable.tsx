// Table for lists: column definitions, row key, optional selected row and click; loading, empty and error
// states come from the caller's query so every list behaves the same (rule web.md). Mockup `.tbl`.
import type { ReactNode } from "react";

export type Column<T> = { key: string; header: ReactNode; cell: (row: T) => ReactNode; width?: string; className?: string };

/** The one row of an empty table body: what is missing and how to add it (rule web.md: every list has an empty state). */
export function EmptyRow({ cols, children }: { cols: number; children: ReactNode }) {
  return <tr className="tbl-empty"><td colSpan={cols}>{children}</td></tr>;
}

export function DataTable<T>({ columns, rows, rowKey, selected, onSelect, className, label, empty }: {
  columns: Column<T>[]; rows: T[]; rowKey: (row: T) => string; selected?: string; onSelect?: (row: T) => void;
  className?: string; label: string; empty?: ReactNode;
}) {
  return (
    <table className={["tbl", className].filter(Boolean).join(" ")} aria-label={label}>
      <thead>
        <tr>{columns.map((c) => <th key={c.key} style={c.width ? { width: c.width } : undefined}>{c.header}</th>)}</tr>
      </thead>
      <tbody>
        {rows.length === 0 && empty && <EmptyRow cols={columns.length}>{empty}</EmptyRow>}
        {rows.map((row) => {
          const key = rowKey(row);
          return (
            <tr
              key={key}
              className={selected === key ? "on" : undefined}
              onClick={onSelect ? () => onSelect(row) : undefined}
              onKeyDown={onSelect ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(row); } } : undefined}
              tabIndex={onSelect ? 0 : undefined}
              aria-selected={onSelect ? selected === key : undefined}
            >
              {columns.map((c) => <td key={c.key} className={c.className}>{c.cell(row)}</td>)}
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
