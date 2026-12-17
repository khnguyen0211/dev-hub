// The signed-in frame: rail + main column. IDE pages (files, builds, runs) fill the viewport with a status bar.
import { useEffect, type ReactNode } from "react";
import { useParams } from "react-router";
import { useProjects } from "../../api/use-projects";
import { Rail } from "./Rail";
import { StatusBar } from "./StatusBar";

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
  return (
    <div className="app">
      <Rail projects={projects} current={current} />
      <main className="main">
        {children}
        {ide && <StatusBar project={projects.find((p) => p.name === current)} />}
      </main>
    </div>
  );
}
