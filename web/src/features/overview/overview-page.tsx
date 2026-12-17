// Overview (mockup home.html): lineage, readiness checks, recent runs and what agents did.
import { useNavigate, useParams } from "react-router";
import type { ReadinessCheck, Run } from "../../api/types";
import { useOverview } from "../../api/use-projects";
import { ProjectMachineTag } from "../../components/project-machine-tag";
import { TopBar } from "../../components/layout/TopBar";
import { StatusChip } from "../../components/ui/Chip";
import { DataTable } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { HelpPopover } from "../../components/ui/HelpPopover";
import { Icon } from "../../components/ui/Icon";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { absoluteTime, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { ActivityTable } from "../activity/activity-table";
import { LineageChart } from "./lineage-chart";
import { readinessText, type ReadinessText } from "./readiness-text";

export function OverviewPage() {
  const { project = "" } = useParams();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const overview = useOverview(project);
  const crumbs = [project, t("Overview", "Tổng quan")];
  if (overview.isPending) return <><TopBar crumbs={crumbs} /><Skeleton lines={8} /></>;
  if (overview.isError) {
    return <><TopBar crumbs={crumbs} /><ErrorState error={overview.error} onRetry={() => overview.refetch()} /></>;
  }
  const data = overview.data;
  const empty = data.revision === 0 && data.build_count === 0;
  const allLink = (to: string, label: string) => (
    <button type="button" className="link small" onClick={() => navigate(`/p/${project}/${to}`)}>{label}</button>
  );
  return (
    <>
      <TopBar crumbs={crumbs} />
      <div className="dash">
        <Panel className="c12" flush title={t("Lineage: revision → build → run", "Phả hệ: revision → build → run")}
          help={<HelpPopover title={t("Lineage", "Phả hệ")}>{t(
            "Each build records the project revision it was published at; each run records the build it tested. Click a box to open it.",
            "Mỗi build ghi lại revision lúc publish; mỗi run ghi lại build đã test. Bấm một ô để mở.")}</HelpPopover>}>
          {empty ? (
            <EmptyState icon="files" title={t("This project is empty", "Dự án chưa có gì")}>
              <code>devhub init {project} --from .</code>
            </EmptyState>
          ) : <LineageChart project={project} lineage={data.lineage} />}
        </Panel>
        <Panel className="c4" title={t("Readiness", "Sẵn sàng")}>
          {data.readiness.map((check) => <Check key={check.key} check={check} text={readinessText(check, data, lang)} />)}
        </Panel>
        <Panel className="c8" flush title={t("Recent runs", "Lần chạy gần đây")} actions={allLink("runs", t("All runs", "Tất cả"))}>
          {data.recent_runs.length === 0 ? (
            <EmptyState icon="terminal" title={t("No runs yet", "Chưa có run")}>
              <code>devhub push-run &lt;name&gt; --build &lt;version&gt; logs/</code>
            </EmptyState>
          ) : (
            <DataTable<Run> label={t("Recent runs", "Lần chạy gần đây")} rows={data.recent_runs} rowKey={(r) => String(r.number)}
              onSelect={(r) => navigate(`/p/${project}/runs?run=${r.number}`)} columns={[
                { key: "name", header: "Run", cell: (r) => <span className="mono">#{r.number} {r.name}</span> },
                { key: "build", header: "Build", cell: (r) => <span className="mono">{r.build ?? "–"}</span> },
                { key: "rev", header: t("Files", "Tệp"), cell: (r) => <span className="mono">{r.build_revision ? `r${r.build_revision}` : "–"}</span> },
                { key: "machine", header: t("Machine", "Máy"), cell: (r) => <ProjectMachineTag name={r.pushed_by} /> },
                { key: "status", header: t("Status", "Kết quả"), cell: (r) => <StatusChip status={r.status} label={r.status} /> },
                { key: "err", header: t("Errors", "Lỗi"), cell: (r) => r.error_count > 0
                  ? <span className="chip fail sq mono">{r.error_count}</span> : <span className="mono tnum muted">0</span> },
                { key: "pulled", header: t("Pulled by", "Kéo về"), cell: (r) => r.pulled_by.length
                  ? <span className="row" style={{ gap: 4 }}>{r.pulled_by.map((m) => <span key={m} className="chip pass sq mono">{m}</span>)}</span>
                  : <span className="chip wait sq">{t("not yet", "chưa")}</span> },
                { key: "at", header: t("At", "Lúc"), cell: (r) => (
                  <time className="mono small muted" title={absoluteTime(r.created_at, lang)}>{shortTime(r.created_at, lang)}</time>) },
              ]} />
          )}
        </Panel>
        <Panel className="c12" flush title={t("What agents did", "Agent đã làm gì")} actions={allLink("activity", t("All", "Tất cả"))}>
          <ActivityTable entries={data.recent_activity} />
        </Panel>
      </div>
    </>
  );
}

function Check({ check, text }: { check: ReadinessCheck; text: ReadinessText }) {
  const icon = check.state === "ok" ? "check" : check.state === "todo" ? "alert" : "info";
  const tone = check.state === "ok" ? "ok" : check.state === "todo" ? "no" : "inf";
  return (
    <div className="chk">
      <span className={`s ${tone}`}><Icon name={icon} small /></span>
      <span>{text.label}<small>{text.detail}</small></span>
      <span />
    </div>
  );
}
