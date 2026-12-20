// Routes. Signed-out visitors go to /login, but /join and /connect answer them in place; "/" opens the first
// project's overview, or the invitations when one waits and there is no project yet.
import type { ReactNode } from "react";
import { createBrowserRouter, Navigate, useLocation } from "react-router";
import { useProjects } from "./api/use-projects";
import { useMe } from "./api/use-session";
import { AppShell } from "./components/layout/AppShell";
import { Skeleton } from "./components/ui/Skeleton";
import { PageTitle } from "./lib/page-title";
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

// The tab reads "DevHub - <page>" (lib/page-title.tsx): every route renders its own title once, in both languages.
type Title = { en: string; vi: string };
const shell = (page: ReactNode, title: Title, ide = false) => (
  <RequireSession><PageTitle {...title} /><AppShell ide={ide}>{page}</AppShell></RequireSession>
);
const outside = (page: ReactNode, title: Title) => <><PageTitle {...title} />{page}</>;

export const router = createBrowserRouter([
  { path: "/login", element: outside(<LoginPage />, { en: "Sign in", vi: "Đăng nhập" }) },
  { path: "/join/:token", element: outside(<JoinPage />, { en: "Join", vi: "Tham gia" }) },
  { path: "/connect", element: outside(<ConnectPage />, { en: "Connect", vi: "Kết nối" }) },
  { path: "/", element: <RequireSession><Home /></RequireSession> },
  { path: "/p/:project/overview", element: shell(<OverviewPage />, { en: "Overview", vi: "Tổng quan" }, true) },
  { path: "/p/:project/files", element: shell(<FilesPage />, { en: "Files", vi: "Tệp" }, true) },
  { path: "/p/:project/builds", element: shell(<BuildsPage />, { en: "Builds", vi: "Build" }, true) },
  { path: "/p/:project/runs", element: shell(<RunsPage />, { en: "Runs", vi: "Run" }, true) },
  { path: "/p/:project/activity", element: shell(<ActivityPage />, { en: "Activity", vi: "Hoạt động" }) },
  { path: "/projects", element: shell(<ProjectsPage />, { en: "Projects", vi: "Dự án" }, true) },
  { path: "/invitations", element: shell(<InvitationsPage />, { en: "Invitations", vi: "Lời mời" }) },
  { path: "/devices", element: shell(<DevicesPage />, { en: "My devices", vi: "Thiết bị của tôi" }) },
  { path: "/roadmap", element: shell(<RoadmapPage />, { en: "Roadmap", vi: "Lộ trình" }) },
  { path: "*", element: <Navigate to="/" replace /> },
]);
