// Runs (mockup 005 round 2 runs.html): runs grouped by build | the run's file as a tab (or the run's overview) | the
// details pane. The run and the active file live in the URL. A click on a run selects it; a click on a file opens it
// as a tab. Right click: open, details, delete (owner).
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { useBuilds, useDeleteRun, useRun, useRuns, type RunFilters } from "../../api/use-builds-runs";
import { useProject } from "../../api/use-projects";
import { TopBar } from "../../components/layout/TopBar";
import { StatusChip } from "../../components/ui/Chip";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import type { MenuEntry } from "../../components/ui/ContextMenu";
import { CopyField } from "../../components/ui/CopyField";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { FileKindPanel } from "../../components/ui/FileKindPanel";
import { InspectorPane, useInspector } from "../../components/ui/InspectorPane";
import { LineageChip } from "../../components/ui/LineageChip";
import { Skeleton } from "../../components/ui/Skeleton";
import { downloadUrl } from "../../lib/api";
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";
import { LogViewer } from "./log-viewer";
import { RunFileTabs } from "./run-file-tabs";
import { RunInspector } from "./run-inspector";
import { RunOverview } from "./run-overview";
import { RunsExplorer, type Show } from "./runs-explorer";
import { useRunTabs } from "./use-run-tabs";

export function RunsPage() {
  const { project = "" } = useParams();
  const t = useT();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [show, setShow] = useState<Show>("all");
  const filters: RunFilters = { has_errors: show === "errors" || undefined, not_pulled: show === "not_pulled" || undefined };
  const runs = useRuns(project, filters);
  const builds = useBuilds(project).data ?? [];
  const canDelete = (useProject(project).data?.permissions ?? []).includes("delete_records");
  const number = params.get("run") ? Number(params.get("run")) : runs.data?.[0]?.number;
  const detail = useRun(project, number);
  const run = detail.data;
  const activeName = params.get("file") ?? undefined;
  const select = (n: number, name?: string) => setParams(name ? { run: String(n), file: name } : { run: String(n) }, { replace: true });
  const tabs = useRunTabs(number, run?.files.map((f) => f.name) ?? [], activeName, (name) => number !== undefined && select(number, name));
  const file = run?.files.find((f) => f.name === activeName);
  const openFile = (n: number, name: string) => { tabs.remember(n, name); select(n, name); };
  const inspector = useInspector(number === undefined ? undefined : `run:${number}/${file?.name ?? ""}`);
  const [toDelete, setToDelete] = useState<number | null>(null);
  const remove = useDeleteRun(project);

  const menu = (n: number, name: string | undefined): MenuEntry[] => [
    ...(name ? [{ key: "open", label: t("Open file", "Mở tệp"), icon: "file" as const, onSelect: () => openFile(n, name) }]
      : [{ key: "open", label: t("Open run", "Mở run"), icon: "terminal" as const, onSelect: () => select(n) }]),
    { key: "details", label: t("View details", "Xem chi tiết"), icon: "info", onSelect: () => { select(n, name); inspector.show(); } },
    ...(canDelete && !name ? [
      { key: "sep", separator: true as const },
      { key: "delete", label: t("Delete run…", "Xoá run…"), icon: "x" as const, danger: true, onSelect: () => setToDelete(n) },
    ] : []),
  ];

  return (
    <>
      <TopBar crumbs={[project, "Runs"]} />
      <div className={inspector.open ? "ide" : "ide no-inspector"}>
        <section className="explorer" aria-label="Runs">
          <RunsExplorer project={project} runs={runs.data ?? []} more={runs.more} builds={builds} show={show} onShow={setShow} menu={menu}
            selected={number === undefined ? undefined : activeName && file ? `r:${number}/${file.name}` : `r:${number}`}
            onSelect={(n, name) => { if (name) openFile(n, name); else select(n); }}
            placeholder={runs.isPending ? <Skeleton lines={6} />
              : runs.failed ? <ErrorState error={runs.error} onRetry={() => runs.refetch()} />
              : runs.data?.length === 0 ? <p className="small muted" style={{ padding: "18px 14px" }}>{t("No runs", "Không có run")}</p>
              : undefined} />
        </section>
        <section className="viewer" aria-label={t("Run", "Run")}>
          {number === undefined ? (runs.data?.length === 0 && (show === "all" ? (
              <EmptyState icon="terminal" title={t("No runs yet", "Chưa có run")}>
                <p>{t("A run appears here once the test machine pushes one.", "Run sẽ hiện ở đây khi máy test push.")}</p>
                <CopyField iconOnly label={t("Command", "Lệnh")} value="devhub push-run smoke --build 1.0.0 service.log env.json" />
              </EmptyState>
            ) : <EmptyState icon="terminal" title={t("No run matches this filter", "Không có run khớp bộ lọc")} />))
            : detail.isPending ? <Skeleton lines={10} />
            : detail.isError ? <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
            : run && (
              <>
                <div className="vbar">
                  <b className="mono" title={run.name}>#{run.number} {run.name}</b>
                  <StatusChip status={run.status} label={run.status} />
                  <LineageChip links={[
                    ...(run.build_revision ? [{ kind: t("files", "tệp"), value: `r${run.build_revision}`,
                      onClick: () => navigate(`/p/${project}/files?revision=${run.build_revision}`) }] : []),
                    ...(run.build ? [{ kind: "build", value: run.build,
                      onClick: () => navigate(`/p/${project}/builds?version=${encodeURIComponent(run.build ?? "")}`) }] : []),
                    { kind: "run", value: `#${run.number}` },
                  ]} />
                </div>
                {tabs.bar.length > 0 && (
                  <RunFileTabs files={tabs.bar.map((name) => run.files.find((f) => f.name === name)!)} active={file?.name} pinned={tabs.pinned}
                    commands={{ onSelect: (name) => select(run.number, name), onClose: tabs.close, onCloseOthers: tabs.closeOthers,
                      onCloseRight: tabs.closeRight, onCloseAll: tabs.closeAll, onTogglePin: tabs.togglePin }} />
                )}
                {!file ? <RunOverview run={run} onOpen={tabs.open} />
                  : file.kind === "text"
                    ? <LogViewer key={`${run.number}/${file.name}`} project={project} run={run.number} file={file.name} />
                    : <div className="scroll"><FileKindPanel name={file.name} kind={file.kind === "archive" ? "archive" : "binary"} size={file.size}
                        sha256={file.sha256} pullCommand={`devhub pull-run ${run.number}`}
                        href={downloadUrl(`/api/v1/projects/${encodeURIComponent(project)}/runs/${run.number}/files/${encodeURIComponent(file.name)}`)} /></div>}
              </>
            )}
        </section>
        <InspectorPane open={inspector.open} onClose={inspector.close}>
          {run && <RunInspector project={project} run={run} active={file} onOpen={tabs.open} />}
        </InspectorPane>
      </div>
      <ConfirmDialog open={toDelete !== null} onOpenChange={(open) => { if (!open) { setToDelete(null); remove.reset(); } }}
        title={t(`Delete run #${toDelete}?`, `Xoá run #${toDelete}?`)} danger icon="x" pending={remove.isPending} error={remove.error}
        description={t(`The run and its files are removed from ${PRODUCT_NAME}. This cannot be undone.`, `Run và các tệp của nó bị xoá khỏi ${PRODUCT_NAME}. Không thể hoàn tác.`)}
        confirmLabel={t("Delete run", "Xoá run")} pendingLabel={t("Deleting…", "Đang xoá…")}
        onConfirm={() => toDelete !== null && remove.mutate(toDelete, {
          onSuccess: () => { setToDelete(null); if (toDelete === number) setParams({}, { replace: true }); },
        })} />
    </>
  );
}
