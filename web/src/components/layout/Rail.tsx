// Left rail: brand, project picker, the MVP pages with counts, the roadmap, theme and language, the owner.
import { NavLink, useNavigate } from "react-router";
import { useLogout, useMe, useMeta } from "../../api/use-session";
import type { ProjectSummary } from "../../api/types";
import { initials } from "../../lib/format";
import { useI18n, type Lang } from "../../lib/i18n";
import { useTheme, type ThemeChoice } from "../../lib/theme";
import { Icon, type IconName } from "../ui/Icon";
import { IconButton } from "../ui/IconButton";
import { Seg } from "../ui/Seg";
import { ProjectPicker } from "./ProjectPicker";

type Item = { to: string; icon: IconName; en: string; vi: string; count?: string | number };

export function Rail({ projects, current }: { projects: ProjectSummary[]; current?: string }) {
  const { t, lang, setLang } = useI18n();
  const theme = useTheme();
  const me = useMe().data;
  const meta = useMeta().data;
  const logout = useLogout();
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
  items.push({ to: "/projects", icon: "layers", en: "Projects", vi: "Dự án", count: projects.length });

  return (
    <aside className="rail" aria-label={t("Main navigation", "Điều hướng chính")}>
      <a className="brand" href="/" onClick={(e) => { e.preventDefault(); navigate("/"); }}>
        <svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true">
          <rect x="1" y="3" width="4" height="10" fill="var(--dev)" /><rect x="6" y="1" width="4" height="14" fill="var(--ink)" />
          <rect x="11" y="5" width="4" height="8" fill="var(--test)" />
        </svg>
        <b>dev-hub</b><span className="ver">{meta?.server_version ?? ""}</span>
      </a>
      <ProjectPicker projects={projects} current={current} />
      <nav className="nav nav-group" aria-label={t("Pages", "Trang")}>
        {items.map((item) => (
          <NavLink key={item.to} to={item.to} className={({ isActive }) => (isActive ? "item on" : "item")}>
            <Icon name={item.icon} />{t(item.en, item.vi)}
            {item.count !== undefined && <span className="n">{item.count}</span>}
          </NavLink>
        ))}
      </nav>
      <nav className="nav nav-group road" aria-label={t("Roadmap", "Lộ trình")}>
        <div className="head"><span className="lbl">{t("Roadmap", "Lộ trình")}</span></div>
        {[["2", "Team", "Nhóm"], ["3", "Apps & API", "Ứng dụng & API"], ["4", "Knowledge search", "Tìm tri thức"],
          ["5", "Harness registry", "Kho harness"]].map(([n, en, vi]) => (
          <NavLink key={n} to={`/roadmap#phase-${n}`} className="item">
            <span className="ph">{n}</span><b>{t(en!, vi!)}</b>
          </NavLink>
        ))}
      </nav>
      <div className="rail-foot">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <Seg<ThemeChoice> mini label={t("Theme", "Giao diện")} value={theme.choice} onChange={theme.setChoice} options={[
            { value: "light", label: <Icon name="sun" small />, title: t("Light", "Sáng") },
            { value: "dark", label: <Icon name="moon" small />, title: t("Dark", "Tối") },
            { value: "system", label: <Icon name="system" small />, title: t("System", "Theo hệ thống") },
          ]} />
          <Seg<Lang> mini label={t("Language", "Ngôn ngữ")} value={lang} onChange={setLang}
            options={[{ value: "en", label: "EN" }, { value: "vi", label: "VI" }]} />
        </div>
        {me && (
          <div className="me">
            <span className="av">{initials(me.name)}</span>
            <span className="grow" style={{ minWidth: 0 }}>
              <b className="ellip">{me.name}</b><span className="ellip" style={{ display: "block" }}>{me.email}</span>
            </span>
            <IconButton icon="x" variant="ghost" label={t("Sign out", "Đăng xuất")}
              onClick={() => logout.mutate(undefined, { onSettled: () => navigate("/login") })} />
          </div>
        )}
      </div>
    </aside>
  );
}
