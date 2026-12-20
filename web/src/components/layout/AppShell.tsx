// The signed-in frame: rail + main column. IDE pages (files, builds, runs) fill the viewport with a status bar.
import { useEffect, useState, type ReactNode } from "react";
import { useLocation, useParams } from "react-router";
import { useProjects } from "../../api/use-projects";
import { Rail } from "./Rail";
import { ShellNavContext } from "./shell-nav-context";
import { StatusBar } from "./StatusBar";
import { TopProgress } from "./TopProgress";

const LAST_PROJECT = "dh-last-project";

export function AppShell({ children, ide }: { children: ReactNode; ide?: boolean }) {
  const { project } = useParams();
  const projects = useProjects().data ?? [];
  // Pages outside a project (Projects, Roadmap) keep the last opened project in the rail.
  useEffect(() => { if (project) localStorage.setItem(LAST_PROJECT, project); }, [project]);
  const remembered = localStorage.getItem(LAST_PROJECT);
  const current = project ?? (projects.some((p) => p.name === remembered) ? remembered! : projects[0]?.name);
  useEffect(() => {
    document.body.classList.toggle("ide-page", Boolean(ide));
    return () => document.body.classList.remove("ide-page");
  }, [ide]);
  // Narrow screens: the rail is a drawer; it closes on a page change and on Escape.
  // Open for the page it was opened on: a page change closes it with no effect needed.
  const location = useLocation();
  const here = location.pathname + location.search;
  const [openOn, setOpenOn] = useState<string | null>(null);
  const navOpen = openOn === here;
  const setNavOpen = (open: boolean) => setOpenOn(open ? here : null);
  useEffect(() => {
    if (!navOpen) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpenOn(null); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navOpen]);
  return (
    <ShellNavContext value={{ open: navOpen, setOpen: setNavOpen }}>
      <div className={navOpen ? "app nav-open" : "app"}>
        <TopProgress />
        <Rail projects={projects} current={current} />
        <button type="button" className="scrim" tabIndex={-1} aria-hidden="true" onClick={() => setNavOpen(false)} />
        <main className="main">
          {children}
          {ide && <StatusBar project={projects.find((p) => p.name === current)} />}
        </main>
      </div>
    </ShellNavContext>
  );
}
