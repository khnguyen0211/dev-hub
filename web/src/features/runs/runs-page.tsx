// Runs (mockup 005 round 2 runs.html): runs grouped by build | the run's file (log lines, or the archive or binary
// panel) with its lineage | details, environment, files and the agent call. The run and the file live in the URL.
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { useBuilds, useRun, useRuns, type RunFilters } from "../../api/use-builds-runs";
import { WhoTag } from "../../components/ui/WhoTag";
import { TopBar } from "../../components/layout/TopBar";
import { StatusChip } from "../../components/ui/Chip";
import { Button } from "../../components/ui/Button";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { KeyValue } from "../../components/ui/KeyValue";
import { LineageChip } from "../../components/ui/LineageChip";
import { Skeleton } from "../../components/ui/Skeleton";
import { absoluteTime, countOf, formatSize, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { downloadUrl } from "../../lib/api";
import { FileKindPanel, kindLabel } from "../../components/ui/FileKindPanel";
import { InspectorPane } from "../../components/ui/InspectorPane";
import { LogViewer } from "./log-viewer";
import { RunFileTabs } from "./run-file-tabs";
import { RunsExplorer, type Show } from "./runs-explorer";


export function RunsPage() {
  const { project = "" } = useParams();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [show, setShow] = useState<Show>("all");
  const filters: RunFilters = { has_errors: show === "errors" || undefined, not_pulled: show === "not_pulled" || undefined };
  const runs = useRuns(project, filters);
  const builds = useBuilds(project).data ?? [];
  const number = params.get("run") ? Number(params.get("run")) : runs.data?.runs[0]?.number;
  const detail = useRun(project, number);
  const run = detail.data;
  const fileName = params.get("file") ?? undefined;
  const open = (n: number, name?: string) => setParams(name ? { run: String(n), file: name } : { run: String(n) }, { replace: true });
  // Tabs the viewer closed, for the run on screen only: another run opens with all its files again.
  const [closed, setClosed] = useState<{ run?: number; names: string[] }>({ names: [] });
  const closedNames = closed.run === number ? closed.names : [];
  const tabs = run?.files.filter((f) => !closedNames.includes(f.name)) ?? [];
  const file = tabs.find((f) => f.name === fileName) ?? tabs.find((f) => f.error_count > 0) ?? tabs[0];
  const closeTab = (name: string) => {
    if (!run) return;
    // Closing the selected tab moves to its right neighbour (or the left one when it was last), as editors do.
    if (name === file?.name) {
      const at = tabs.findIndex((f) => f.name === name);
      const next = tabs[at + 1] ?? tabs[at - 1];
      setParams(next ? { run: String(run.number), file: next.name } : { run: String(run.number) }, { replace: true });
    }
    setClosed({ run: run.number, names: [...closedNames, name] });
  };
  const openFile = (name: string) => {
    if (!run) return;
    setClosed({ run: run.number, names: closedNames.filter((n) => n !== name) });
    open(run.number, name);
  };

  return (
    <>
      <TopBar crumbs={[project, "Runs"]} />
      <div className="ide">
        <section className="explorer" aria-label="Runs">
          <RunsExplorer project={project} runs={runs.data?.runs ?? []} builds={builds} show={show} onShow={setShow}
            selected={number === undefined ? undefined : fileName && file ? `r:${number}/${file.name}` : `r:${number}`}
            onSelect={open}
            placeholder={runs.isPending ? <Skeleton lines={6} />
              : runs.isError ? <ErrorState error={runs.error} onRetry={() => runs.refetch()} />
              : runs.data.runs.length === 0 ? (
                <EmptyState icon="terminal" title={t("No runs", "Không có run")}>
                  <code>devhub push-run smoke --build 1.0.0 service.log env.json</code>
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
                <RunFileTabs files={tabs} active={file?.name} onSelect={(name) => open(run.number, name)} onClose={closeTab} />
                {!file && (
                  <div className="scroll">
                    <EmptyState icon="terminal" title={t("No file open", "Chưa mở tệp nào")}>
                      <Button size="sm" onClick={() => setClosed({ run: run.number, names: [] })}>{t("Reopen all files", "Mở lại tất cả tệp")}</Button>
                    </EmptyState>
                  </div>
                )}
                {file && (file.kind === "text"
                  ? <LogViewer key={`${run.number}/${file.name}`} project={project} run={run.number} file={file.name} />
                  : <div className="scroll"><FileKindPanel name={file.name} kind={file.kind === "archive" ? "archive" : "binary"} size={file.size}
                      sha256={file.sha256} pullCommand={`devhub pull-run ${run.number}`}
                      href={downloadUrl(`/api/v1/projects/${encodeURIComponent(project)}/runs/${run.number}/files/${encodeURIComponent(file.name)}`)} /></div>)}
              </>
            )}
        </section>
        <InspectorPane>
          {run && (
            <>
              <div className="isec">
                <KeyValue tight items={[
                  [t("Pushed by", "Đẩy bởi"), <WhoTag who={run.pushed_by} />],
                  [t("At", "Lúc"), <time className="mono small" title={absoluteTime(run.created_at, lang)}>{shortTime(run.created_at, lang)}</time>],
                  [t("Error lines", "Dòng lỗi"), run.errors_counted ? <span className="mono">{run.error_count}</span>
                    : <span className="small muted">{t("not counted (no text file)", "không đếm (không có file văn bản)")}</span>],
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
                {file?.kind === "text" ? <>
                  <pre className="code">{`read_run_log(project="${project}",
  run=${run.number}, file="${file.name}",
  grep="ERROR")`}</pre>
                  <p className="xs muted" style={{ marginTop: 6 }}>CLI: <code>devhub pull-run {run.number}</code></p>
                </> : <>
                  {/* read_run_log refuses archives and binaries (not_readable): only the download is offered */}
                  <pre className="code">devhub pull-run {run.number}</pre>
                  <p className="xs muted" style={{ marginTop: 6 }}>{t("Downloads the files and checks each SHA-256.", "Tải tệp về và kiểm tra từng SHA-256.")}</p>
                </>}
              </div>
              <div className="isec">
                <div className="lbl">{t("Files", "Tệp")}</div>
                {run.files.map((f) => (
                  <button key={f.name} type="button" className={f.name === file?.name ? "vrow filerow on" : "vrow filerow"}
                    style={{ gridTemplateColumns: "1fr auto" }} onClick={() => openFile(f.name)}
                    title={closedNames.includes(f.name) ? t("Closed: click to open again", "Đã đóng: bấm để mở lại") : f.name}>
                    <span className={closedNames.includes(f.name) ? "mono small ellip faint" : "mono small ellip"}>{f.name}</span>
                    <span className="d">{formatSize(f.size)}{f.line_count !== null ? ` · ${countOf(f.line_count, t("line", "dòng"), t("lines", "dòng"))}` : ` · ${kindLabel(f.kind, t)}`}</span>
                  </button>
                ))}
              </div>
            </>
          )}
        </InspectorPane>
      </div>
    </>
  );
}
