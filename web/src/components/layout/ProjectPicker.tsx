// Project switcher at the top of the rail: current project, my role, and the other projects (Radix popover).
import { Popover } from "radix-ui";
import { useNavigate } from "react-router";
import type { ProjectSummary } from "../../api/types";
import { initials } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { Icon } from "../ui/Icon";

export function ProjectPicker({ projects, current }: { projects: ProjectSummary[]; current?: string }) {
  const t = useT();
  const navigate = useNavigate();
  const active = projects.find((p) => p.name === current);
  return (
    <Popover.Root>
      <Popover.Trigger className="ws" aria-label={t("Switch project", "Đổi dự án")}>
        <span className="mark">{initials(active?.name ?? "—")}</span>
        <span className="grow">
          <b className="ellip">{active?.name ?? t("No project", "Chưa có dự án")}</b>
          <span>{active ? `${active.role} · r${active.revision}` : t("Create one in Projects", "Tạo ở mục Dự án")}</span>
        </span>
        <span className="chv"><Icon name="chev" small /></span>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content className="pop" sideOffset={4} align="start" style={{ width: 240, padding: 6 }}>
          {projects.map((p) => (
            <a key={p.name} href={`/p/${p.name}/overview`} className={p.name === current ? "pick on" : "pick"}
              onClick={(e) => { e.preventDefault(); navigate(`/p/${p.name}/overview`); }}>
              <span className="mark">{initials(p.name)}</span>
              <span className="grow ellip small">{p.name}</span>
              <span className="xs muted mono">{p.role}</span>
            </a>
          ))}
          <a href="/projects" className="pick" onClick={(e) => { e.preventDefault(); navigate("/projects"); }}>
            <Icon name="plus" small /><span className="small">{t("All projects", "Tất cả dự án")}</span>
          </a>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
