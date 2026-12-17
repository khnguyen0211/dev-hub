// The activity table (who did what, refusals marked), shared by Overview and Activity.
import type { Activity } from "../../api/types";
import { ProjectMachineTag } from "../../components/project-machine-tag";
import { DataTable } from "../../components/ui/DataTable";
import { absoluteTime, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";

export function ActivityTable({ entries }: { entries: Activity[] }) {
  const { t, lang } = useI18n();
  return (
    <DataTable<Activity> label={t("Activity", "Hoạt động")} rows={entries} rowKey={(a) => String(a.id)} columns={[
      { key: "at", header: t("At", "Lúc"), width: "140px", cell: (a) => (
        <time className="mono small muted" title={absoluteTime(a.created_at, lang)}>{shortTime(a.created_at, lang)}</time>) },
      { key: "who", header: t("Who", "Ai"), width: "150px", cell: (a) => a.is_machine
        ? <ProjectMachineTag name={a.actor} /> : <span className="small">{a.actor}</span> },
      { key: "kind", header: t("Kind", "Loại"), width: "100px", cell: (a) => <span className="chip plain">{a.kind}</span> },
      { key: "action", header: t("Action", "Hành động"), width: "160px", cell: (a) => <span className="mono small">{a.action}</span> },
      { key: "summary", header: t("Summary", "Tóm tắt"), className: "wrap", cell: (a) => (
        <span className="small">
          {a.outcome === "refused" && <span className="chip fail sq" style={{ marginRight: 8 }}>{t("refused", "bị từ chối")}</span>}
          {a.summary}
        </span>) },
    ]} />
  );
}
