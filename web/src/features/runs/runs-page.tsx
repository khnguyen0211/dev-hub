// Runs (mockup runs.html): filtered list | run with its lineage and log viewer | environment, files, pulls.
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { useBuilds, useRun, useRuns, type RunFilters } from "../../api/use-builds-runs";
import { ProjectMachineTag } from "../../components/project-machine-tag";
import { TopBar } from "../../components/layout/TopBar";
import { StatusChip } from "../../components/ui/Chip";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { KeyValue } from "../../components/ui/KeyValue";
import { LineageChip } from "../../components/ui/LineageChip";
import { Skeleton } from "../../components/ui/Skeleton";
import { absoluteTime, formatSize, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { LogViewer } from "./log-viewer";
import { RunsExplorer, type Show } from "./runs-explorer";


export function RunsPage() {
  const { project = "" } = useParams();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [show, setShow] = useState<Show>("all");
  const [build, setBuild] = useState("");
  const filters: RunFilters = { build: build || undefined, has_errors: show === "errors" || undefined, not_pulled: show === "not_pulled" || undefined };
  const runs = useRuns(project, filters);
  const builds = useBuilds(project).data ?? [];
  const number = params.get("run") ? Number(params.get("run")) : runs.data?.runs[0]?.number;
  const detail = useRun(project, number);
  const run = detail.data;
  const [fileName, setFileName] = useState<string | undefined>();
  const file = run?.files.find((f) => f.name === fileName) ?? run?.files.find((f) => f.error_count > 0) ?? run?.files[0];

  return (
    <>
      <TopBar crumbs={[project, "Runs"]} />
      <div className="ide">
        <section className="explorer" aria-label="Runs">
          <RunsExplorer runs={runs.data?.runs ?? []} builds={builds} show={show} onShow={setShow} build={build} onBuild={setBuild}
            open={number} detail={run} file={file?.name}
            onRun={(n) => { setFileName(undefined); setParams({ run: String(n) }, { replace: true }); }} onFile={setFileName}
            placeholder={runs.isPending ? <Skeleton lines={6} />
              : runs.isError ? <ErrorState error={runs.error} onRetry={() => runs.refetch()} />
              : runs.data.runs.length === 0 ? (
                <EmptyState icon="terminal" title={t("No runs", "Không có run")}>
                  <code>devhub push-run &lt;name&gt; --build &lt;version&gt; logs/</code>
                </EmptyState>
              ) : undefined} />
        </section>
        <section className="viewer" aria-label={t("Run", "Run")}>
          {number === undefined ? null : detail.isPending ? <Skeleton lines={10} />
            : detail.isError ? <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
            : run && (
              <>
                <div className="vbar">
                  <b className="mono">#{run.number} {run.name}</b>
                  <StatusChip status={run.status} label={run.status} />
                  <LineageChip links={[
                    ...(run.build_revision ? [{ kind: t("files", "tệp"), value: `r${run.build_revision}`,
                      onClick: () => navigate(`/p/${project}/files?revision=${run.build_revision}`) }] : []),
                    ...(run.build ? [{ kind: "build", value: run.build,
                      onClick: () => navigate(`/p/${project}/builds?version=${encodeURIComponent(run.build ?? "")}`) }] : []),
                    { kind: "run", value: `#${run.number}` },
                  ]} />
                </div>
                <div className="ftabs" role="tablist" aria-label={t("Run files", "Tệp của run")}>
                  {run.files.map((f) => (
                    <button key={f.name} type="button" role="tab" aria-selected={f.name === file?.name}
                      className={f.name === file?.name ? "on" : undefined} onClick={() => setFileName(f.name)}>
                      <i className="t" />{f.name}{f.error_count > 0 && <span style={{ color: "var(--fail)" }}> {f.error_count}</span>}
                    </button>
                  ))}
                </div>
                {file && <LogViewer key={`${run.number}/${file.name}`} project={project} run={run.number} file={file.name} isText={file.is_text} />}
              </>
            )}
        </section>
        <section className="inspector scroll" aria-label={t("Details", "Chi tiết")}>
          {run && (
            <>
              <div className="isec">
                <div className="lbl">{t("Details", "Chi tiết")}</div>
                <KeyValue tight items={[
                  [t("Pushed by", "Đẩy bởi"), <ProjectMachineTag name={run.pushed_by} />],
                  [t("At", "Lúc"), <time className="mono small" title={absoluteTime(run.created_at, lang)}>{shortTime(run.created_at, lang)}</time>],
                  [t("Error lines", "Dòng lỗi"), <span className="mono">{run.error_count}</span>],
                  [t("Pulled by", "Kéo về bởi"), run.pulled_by.length ? <span className="row" style={{ gap: 4 }}>{run.pulled_by.map((m) => <span key={m} className="chip pass sq mono">{m}</span>)}</span>
                    : <span className="chip wait sq">{t("nobody yet", "chưa ai")}</span>],
                ]} />
              </div>
              <div className="isec">
                <div className="lbl">{t("Environment", "Môi trường")}</div>
                {Object.keys(run.environment).length === 0 ? <p className="small muted">–</p>
                  : <KeyValue tight items={Object.entries(run.environment).map(([k, v]) => [<span className="mono">{k}</span>, <span className="mono">{v}</span>])} />}
              </div>
              <div className="isec">
                <div className="lbl">{t("Summary", "Tóm tắt")}</div>
                <p className="small" style={{ whiteSpace: "pre-wrap" }}>{run.summary || <span className="muted">–</span>}</p>
              </div>
              <div className="isec">
                <div className="lbl">{t("For an agent", "Cho agent")}</div>
                <pre className="code">{`read_run_log(project="${project}",
  run=${run.number}, file="${file?.name ?? ""}",
  grep="ERROR")`}</pre>
                <p className="xs muted" style={{ marginTop: 6 }}>CLI: <code>devhub pull-run {run.number}</code></p>
              </div>
              <div className="isec">
                <div className="lbl">{t("Files", "Tệp")}</div>
                {run.files.map((f) => (
                  <div key={f.name} className="vrow" style={{ gridTemplateColumns: "1fr auto" }}>
                    <span className="mono small ellip">{f.name}</span>
                    <span className="d">{formatSize(f.size)}{f.line_count !== null ? ` · ${f.line_count} ${t("lines", "dòng")}` : ""}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
    </>
  );
}
