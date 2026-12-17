// Routes. Signed-out visitors go to /login, but /join and /connect answer them in place; "/" opens the first
// project's overview, or the invitations when one waits and there is no project yet.
import type { ReactNode } from "react";
import { createBrowserRouter, Navigate, useLocation } from "react-router";
import { useProjects } from "./api/use-projects";
import { useMe } from "./api/use-session";
import { AppShell } from "./components/layout/AppShell";
import { Skeleton } from "./components/ui/Skeleton";
import { ActivityPage } from "./features/activity/activity-page";
import { LoginPage } from "./features/auth/login-page";
import { useMyInvitations } from "./api/use-invitations";
import { BuildsPage } from "./features/builds/builds-page";
import { ConnectPage } from "./features/connect/connect-page";
import { DevicesPage } from "./features/devices/devices-page";
import { FilesPage } from "./features/files/files-page";
import { InvitationsPage } from "./features/invitations/invitations-page";
import { JoinPage } from "./features/join/join-page";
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
  const invitations = useMyInvitations();
  if (projects.isPending || invitations.isPending) return <Skeleton lines={4} />;
  const first = projects.data?.[0];
  const empty = invitations.data?.length ? "/invitations" : "/projects";
  return <Navigate to={first ? `/p/${first.name}/overview` : empty} replace />;
}

const shell = (page: ReactNode, ide = false) => (
  <RequireSession><AppShell ide={ide}>{page}</AppShell></RequireSession>
);

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/join/:token", element: <JoinPage /> },
  { path: "/connect", element: <ConnectPage /> },
  { path: "/", element: <RequireSession><Home /></RequireSession> },
  { path: "/p/:project/overview", element: shell(<OverviewPage />, true) },
  { path: "/p/:project/files", element: shell(<FilesPage />, true) },
  { path: "/p/:project/builds", element: shell(<BuildsPage />, true) },
  { path: "/p/:project/runs", element: shell(<RunsPage />, true) },
  { path: "/p/:project/activity", element: shell(<ActivityPage />) },
  { path: "/projects", element: shell(<ProjectsPage />, true) },
  { path: "/invitations", element: shell(<InvitationsPage />) },
  { path: "/devices", element: shell(<DevicesPage />) },
  { path: "/roadmap", element: shell(<RoadmapPage />) },
  { path: "*", element: <Navigate to="/" replace /> },
]);
