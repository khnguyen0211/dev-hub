// Panel: a bordered surface with an optional header (label, help, actions). Mockup `.panel`.
import type { ReactNode } from "react";

export function Panel({ title, help, actions, children, className, bodyClassName, flush }: {
  title?: ReactNode; help?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string;
  bodyClassName?: string; flush?: boolean;
}) {
  return (
    <section className={["panel", className].filter(Boolean).join(" ")}>
      {(title || actions) && (
        <header className="panel-h">
          {title && <h2 className="lbl">{title}</h2>}
          {help}
          <div className="grow" />
          {actions}
        </header>
      )}
      <div className={flush ? ["panel-flush", bodyClassName].filter(Boolean).join(" ") : ["panel-b", bodyClassName].filter(Boolean).join(" ")}>{children}</div>
    </section>
  );
}
