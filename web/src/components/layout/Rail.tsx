// Left rail: brand, project picker, the project pages with counts, my invitations and devices, the roadmap, theme
// and language, the signed-in user. The brand, the picker and the foot stay in place; only the menu scrolls.
import { useState } from "react";
import { NavLink, useNavigate } from "react-router";
import { useMyDevices } from "../../api/use-devices";
import { useMyInvitations } from "../../api/use-invitations";
import { useMe, useMeta } from "../../api/use-session";
import type { ProjectSummary } from "../../api/types";
import { initials } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { Icon, type IconName } from "../ui/Icon";
import { IconButton } from "../ui/IconButton";
import { BrandMark } from "./BrandMark";
import { Wordmark } from "./Wordmark";
import { PreferenceControls } from "./PreferenceControls";
import { ProjectPicker } from "./ProjectPicker";
import { formatServerVersion } from "../../lib/server-version";
import { usePersistentFlag } from "../../lib/use-persistent-flag";
import { useTabTogglesMenu } from "../../lib/use-tab-toggles-menu";
import { SignOutDialog } from "./SignOutDialog";

function RailItem({ item }: { item: Item }) {
  const { t } = useI18n();
  return (
    <NavLink to={item.to} className={({ isActive }) => (isActive ? "item on" : "item")} title={t(item.en, item.vi)}>
      <Icon name={item.icon} /><span className="txt">{t(item.en, item.vi)}</span>
      {item.count !== undefined && <span className="n">{item.count}</span>}
    </NavLink>
  );
}

type Item = { to: string; icon: IconName; en: string; vi: string; count?: string | number };

export function Rail({ projects, current }: { projects: ProjectSummary[]; current?: string }) {
  const { t } = useI18n();
  const me = useMe().data;
  const version = formatServerVersion(useMeta().data);
  const [collapsed, setCollapsed] = usePersistentFlag("dh-rail-collapsed", false);
  useTabTogglesMenu(() => setCollapsed(!collapsed));
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const navigate = useNavigate();
  const active = projects.find((p) => p.name === current);
  const base = current ? `/p/${current}` : undefined;
  const items: Item[] = base ? [
    { to: `${base}/overview`, icon: "home", en: "Overview", vi: "Tổng quan" },
    { to: `${base}/files`, icon: "files", en: "Files", vi: "Tệp", count: active ? `r${active.revision}` : undefined },
    { to: `${base}/builds`, icon: "box", en: "Builds", vi: "Build", count: active?.build_count },
    { to: `${base}/runs`, icon: "terminal", en: "Runs", vi: "Run", count: active?.run_count },
    { to: `${base}/activity`, icon: "history", en: "Activity", vi: "Hoạt động" },
  ] : [];
  const mine: Item[] = [
    { to: "/invitations", icon: "users", en: "Invitations", vi: "Lời mời", count: useMyInvitations().data?.length || undefined },
    { to: "/devices", icon: "laptop", en: "My devices", vi: "Thiết bị của tôi", count: useMyDevices().data?.length || undefined },
  ];
  // The project being looked at stays selected on the projects page (it would otherwise show the first one by name).
  const projectsPage = current ? `/projects?project=${encodeURIComponent(current)}` : "/projects";
  items.push({ to: projectsPage, icon: "layers", en: "Projects", vi: "Dự án", count: projects.length });

  return (
    <aside className={collapsed ? "rail collapsed" : "rail"} aria-label={t("Main navigation", "Điều hướng chính")}>
      <a className="brand" href="/" onClick={(e) => { e.preventDefault(); navigate("/"); }}>
        <BrandMark />
        <span className="brand-text"><Wordmark /><span className="ver" title={version?.title}>{version?.text ?? ""}</span></span>
      </a>
      <ProjectPicker projects={projects} current={current} />
      <div className="rail-scroll">
        <nav className="nav nav-group" aria-label={t("Pages", "Trang")}>
          {items.map((item) => <RailItem key={item.to} item={item} />)}
        </nav>
        <nav className="nav nav-group" aria-label={t("You", "Bạn")}>
          <div className="head"><span className="lbl">{t("You", "Bạn")}</span></div>
          {mine.map((item) => <RailItem key={item.to} item={item} />)}
        </nav>
        <nav className="nav nav-group road" aria-label={t("Roadmap", "Lộ trình")}>
          <div className="head"><span className="lbl">{t("Roadmap", "Lộ trình")}</span></div>
          {[["2", "Team", "Nhóm"], ["3", "Apps & API", "Ứng dụng & API"], ["4", "Knowledge search", "Tìm tri thức"],
            ["5", "Harness registry", "Kho harness"]].map(([n, en, vi]) => (
            <NavLink key={n} to={`/roadmap#phase-${n}`} className="item" title={t(en!, vi!)}>
              <span className="ph">{n}</span><b className="txt">{t(en!, vi!)}</b>
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="rail-foot">
        <button type="button" className="rail-toggle" aria-expanded={!collapsed}
          aria-label={collapsed ? t("Expand menu", "Mở rộng menu") : t("Collapse menu", "Thu gọn menu")} title={`${collapsed ? t("Expand menu", "Mở rộng menu") : t("Collapse menu", "Thu gọn menu")} (Tab)`} onClick={() => setCollapsed(!collapsed)}>
          <Icon name="panelLeft" /><span className="txt" aria-hidden="true">{t("Collapse menu", "Thu gọn menu")}</span><kbd className="rail-kbd txt" aria-hidden="true">Tab</kbd>
        </button>
        <div className="row" style={{ justifyContent: "space-between" }}>
          <PreferenceControls />
        </div>
        {me && (
          <div className="me">
            <span className="av">{initials(me.name)}</span>
            <span className="grow me-text" style={{ minWidth: 0 }}>
              <b className="ellip">{me.name}</b><span className="ellip" style={{ display: "block" }}>{me.email}</span>
            </span>
            <IconButton icon="logout" variant="ghost" label={t("Sign out", "Đăng xuất")} onClick={() => setConfirmSignOut(true)} />
          </div>
        )}
        <SignOutDialog open={confirmSignOut} onOpenChange={setConfirmSignOut} name={me?.name} />
      </div>
    </aside>
  );
}
