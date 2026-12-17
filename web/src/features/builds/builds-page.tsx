// Builds (mockup builds.html): list | detail (build-detail.tsx) | details, runs and the agent call.
// Pinning is offered only when the server lists the permission.
import { useNavigate, useParams, useSearchParams } from "react-router";
import type { Build } from "../../api/types";
import { useBuild, useBuilds } from "../../api/use-builds-runs";
import { useProject } from "../../api/use-projects";
import { TopBar } from "../../components/layout/TopBar";
import { ProjectMachineTag } from "../../components/project-machine-tag";
import { DataTable } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { KeyValue } from "../../components/ui/KeyValue";
import { Skeleton } from "../../components/ui/Skeleton";
import { absoluteTime, formatSize, shortDate, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { BuildDetail } from "./build-detail";

const sizeOf = (b: Build) => b.files.reduce((n, f) => n + f.size, 0);

export function BuildsPage() {
  const { project = "" } = useParams();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const builds = useBuilds(project);
  const selected = params.get("version") ?? builds.data?.[0]?.version;
  const detail = useBuild(project, selected);
  const permissions = useProject(project).data?.permissions ?? [];
  const build = detail.data?.build;
  const total = (builds.data ?? []).reduce((n, b) => n + sizeOf(b), 0);

  return (
    <>
      <TopBar crumbs={[project, t("Builds", "Build")]} />
      <div className="ide blds">
        <section className="explorer" aria-label={t("Builds", "Build")}>
          <div className="pane-h"><span className="lbl">{t("Builds", "Build")} {builds.data?.length ?? 0} · {formatSize(total)}</span></div>
          <div className="scroll">
            {builds.isPending ? <Skeleton lines={6} />
              : builds.isError ? <ErrorState error={builds.error} onRetry={() => builds.refetch()} />
              : builds.data.length === 0 ? (
                <EmptyState icon="box" title={t("No builds yet", "Chưa có build")}>
                  <code>devhub publish-build 1.0.0 out/Setup.msi</code>
                </EmptyState>
              ) : (
                <DataTable<Build> className="blist" label={t("Builds", "Build")} rows={builds.data} rowKey={(b) => b.version}
                  selected={selected} onSelect={(b) => setParams({ version: b.version }, { replace: true })} columns={[
                    { key: "v", header: t("Version", "Phiên bản"), cell: (b) => (
                      <span className="col" style={{ gap: 0 }}>
                        <b className="mono">{b.version}{b.pinned && <span title={t("pinned", "đã ghim")}> ●</span>}</b>
                        <span className="xs muted mono">{shortDate(b.created_at, lang)} · {formatSize(sizeOf(b))}</span>
                      </span>) },
                    { key: "rev", header: t("Files", "Tệp"), cell: (b) => <span className="mono small">{b.revision !== null ? `rev r${b.revision}` : "–"}</span> },
                    { key: "runs", header: "Runs", cell: (b) => <span className="mono small">{b.run_count}</span> },
                    { key: "err", header: t("Errors", "Lỗi"), cell: (b) => b.error_count > 0
                      ? <span className="chip fail sq mono">{b.error_count}</span> : <span className="mono small muted">0</span> },
                  ]} />
              )}
          </div>
        </section>
        <section className="viewer" aria-label="Build">
          {!selected ? null : detail.isPending ? <Skeleton lines={8} />
            : detail.isError ? <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
            : build && <BuildDetail project={project} build={build} runs={detail.data.runs} canPin={permissions.includes("pin_build")} />}
        </section>
        <section className="inspector scroll" aria-label={t("Details", "Chi tiết")}>
          {build && (
            <>
              <div className="isec">
                <div className="lbl">{t("Details", "Chi tiết")}</div>
                <KeyValue tight items={[
                  [t("Published by", "Publish bởi"), <ProjectMachineTag name={build.published_by} />],
                  [t("At", "Lúc"), <time className="mono small" title={absoluteTime(build.created_at, lang)}>{shortTime(build.created_at, lang)}</time>],
                  ["Commit", <span className="mono small">{build.git_commit ?? "–"}</span>],
                  [t("Files", "Tệp"), <span className="mono small">{build.revision !== null ? `r${build.revision}` : "–"}</span>],
                  [t("Kept", "Giữ lại"), <span className="small">{build.pinned ? t("pinned", "đã ghim") : t("while among the newest", "khi còn trong nhóm mới nhất")}</span>],
                ]} />
              </div>
              <div className="isec">
                <div className="lbl">{t("Runs on this build", "Run trên build này")}</div>
                {(detail.data?.runs ?? []).length === 0 ? <p className="small muted">{t("No run yet.", "Chưa có run.")}</p>
                  : detail.data?.runs.map((r) => (
                    <button key={r.number} type="button" className="mono small row"
                      style={{ background: "none", border: 0, padding: "3px 0", cursor: "pointer", color: "inherit", width: "100%", whiteSpace: "nowrap", justifyContent: "flex-start" }}
                      onClick={() => navigate(`/p/${project}/runs?run=${r.number}`)}>
                      <span className="muted">{shortDate(r.created_at, lang)}</span><span>{r.name}</span>·
                      <span style={{ color: r.error_count > 0 ? "var(--fail)" : undefined }}>{r.error_count} {t("errors", "lỗi")}</span>
                    </button>
                  ))}
              </div>
              <div className="isec">
                <div className="lbl">{t("For an agent", "Cho agent")}</div>
                <pre className="code">devhub pull-build {build.version}</pre>
                <p className="xs muted" style={{ marginTop: 6 }}>{t("Downloads the files and checks each SHA-256.", "Tải tệp về và kiểm tra từng SHA-256.")}</p>
              </div>
            </>
          )}
        </section>
      </div>
    </>
  );
}
