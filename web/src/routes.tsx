// Routes (tech design D2.3). Signed-out visitors go to /login; "/" opens the first project's overview.
import type { ReactNode } from "react";
import { createBrowserRouter, Navigate, useLocation } from "react-router";
import { useProjects } from "./api/use-projects";
import { useMe } from "./api/use-session";
import { AppShell } from "./components/layout/AppShell";
import { Skeleton } from "./components/ui/Skeleton";
import { ActivityPage } from "./features/activity/activity-page";
import { LoginPage } from "./features/auth/login-page";
import { BuildsPage } from "./features/builds/builds-page";
import { FilesPage } from "./features/files/files-page";
import { OverviewPage } from "./features/overview/overview-page";
import { ProjectsPage } from "./features/projects/projects-page";
import { RoadmapPage } from "./features/roadmap/roadmap-page";
import { RunsPage } from "./features/runs/runs-page";

function RequireSession({ children }: { children: ReactNode }) {
  const me = useMe();
  const location = useLocation();
  if (me.isPending) return <Skeleton lines={4} />;
  if (!me.data) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <>{children}</>;
}

function Home() {
  const projects = useProjects();
  if (projects.isPending) return <Skeleton lines={4} />;
  const first = projects.data?.[0];
  return <Navigate to={first ? `/p/${first.name}/overview` : "/projects"} replace />;
}

const shell = (page: ReactNode, ide = false) => (
  <RequireSession><AppShell ide={ide}>{page}</AppShell></RequireSession>
);

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/", element: <RequireSession><Home /></RequireSession> },
  { path: "/p/:project/overview", element: shell(<OverviewPage />, true) },
  { path: "/p/:project/files", element: shell(<FilesPage />, true) },
  { path: "/p/:project/builds", element: shell(<BuildsPage />, true) },
  { path: "/p/:project/runs", element: shell(<RunsPage />, true) },
  { path: "/p/:project/activity", element: shell(<ActivityPage />) },
  { path: "/projects", element: shell(<ProjectsPage />, true) },
  { path: "/roadmap", element: shell(<RoadmapPage />) },
  { path: "*", element: <Navigate to="/" replace /> },
]);
