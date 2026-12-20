// Top bar: breadcrumbs (project / page) and page actions on the right.
import type { ReactNode } from "react";
import { useT } from "../../lib/i18n";
import { IconButton } from "../ui/IconButton";
import { useShellNav } from "./shell-nav-context";

export function TopBar({ crumbs, children }: { crumbs: ReactNode[]; children?: ReactNode }) {
  const t = useT();
  const nav = useShellNav();
  return (
    <header className="top">
      <IconButton icon="panelLeft" variant="ghost" className="nav-burger" label={t("Open menu", "Mở menu")}
        aria-expanded={nav.open} onClick={() => nav.setOpen(!nav.open)} />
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
