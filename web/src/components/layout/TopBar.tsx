// Top bar: breadcrumbs (project / page) and page actions on the right.
import type { ReactNode } from "react";

export function TopBar({ crumbs, children }: { crumbs: ReactNode[]; children?: ReactNode }) {
  return (
    <header className="top">
      <nav className="crumbs" aria-label="Breadcrumb">
        {crumbs.map((crumb, index) => (
          <span key={index} className="row" style={{ gap: 8 }}>
            {index > 0 && <span className="sep">/</span>}
            {index === crumbs.length - 1 ? <b>{crumb}</b> : <span>{crumb}</span>}
          </span>
        ))}
      </nav>
      <div className="grow" />
      {children}
    </header>
  );
}
