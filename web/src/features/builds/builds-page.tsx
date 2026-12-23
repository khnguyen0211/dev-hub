// Builds (mockup 005 round 2 builds.html): the project's builds as a tree rooted at the project, each build a
// folder holding its files | the build overview or the open file | details of the build or the file.
// The build and the file live in the URL (?version=&file=). Pinning is offered only when the server lists it.
import { useMemo, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import type { Build } from "../../api/types";
import { useBuild, useBuilds, useDeleteBuild } from "../../api/use-builds-runs";
import { useProject } from "../../api/use-projects";
import { TopBar } from "../../components/layout/TopBar";
import { WhoTag } from "../../components/ui/WhoTag";
import { ErrorState } from "../../components/ui/ErrorState";
import { HelpPopover } from "../../components/ui/HelpPopover";
import { Input } from "../../components/ui/Input";
import { EmptyState } from "../../components/ui/EmptyState";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { CopyField } from "../../components/ui/CopyField";
import type { MenuEntry } from "../../components/ui/ContextMenu";
import { InspectorPane, useInspector } from "../../components/ui/InspectorPane";
import { KeyValue } from "../../components/ui/KeyValue";
import { LoadMore } from "../../components/ui/LoadMore";
import { ProjectTreeHeader } from "../../components/ui/ProjectTreeHeader";
import { Skeleton } from "../../components/ui/Skeleton";
import { Tree } from "../../components/ui/Tree";
import { absoluteTime, countOf, formatSize, shortCommit, shortDate, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { treeFromBuilds } from "../../lib/tree-model";
import { BuildDetail } from "./build-detail";
import { kindLabel } from "../../components/ui/FileKindPanel";
import { BuildFileView } from "./build-file-view";

const sizeOf = (b: Build) => b.files.reduce((n, f) => n + f.size, 0);

export function BuildsPage() {
  const { project = "" } = useParams();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [filter, setFilter] = useState("");
  const builds = useBuilds(project);
  const selected = params.get("version") ?? builds.data?.[0]?.version;
  const fileName = params.get("file") ?? undefined;
  const detail = useBuild(project, selected);
  const permissions = useProject(project).data?.permissions ?? [];
  const build = detail.data?.build;
  const file = build?.files.find((f) => f.name === fileName);
  const total = (builds.data ?? []).reduce((n, b) => n + sizeOf(b), 0);
  const nodes = useMemo(() => treeFromBuilds(builds.data ?? [], formatSize), [builds.data]);
  const open = (version: string, name?: string) =>
    setParams(name ? { version, file: name } : { version }, { replace: true });
  const onSelect = (id: string) => {
    const [version = "", ...rest] = id.slice(2).split("/");
    open(version, rest.length ? rest.join("/") : undefined);
  };

  const inspector = useInspector(selected ? `${selected}/${file?.name ?? ""}` : undefined);
  const [toDelete, setToDelete] = useState<string | null>(null);
  const remove = useDeleteBuild(project);
  const menu = (node: { id: string; kind: string }): MenuEntry[] => {
    const [version = "", ...rest] = node.id.slice(2).split("/");
    const name = rest.length ? rest.join("/") : undefined;
    return [
      { key: "open", label: name ? t("Open file", "Mở tệp") : t("Open build", "Mở build"), icon: name ? "file" : "box", onSelect: () => open(version, name) },
      { key: "details", label: t("View details", "Xem chi tiết"), icon: "info", onSelect: () => { open(version, name); inspector.show(); } },
      ...(permissions.includes("delete_records") && !name ? [
        { key: "sep", separator: true as const },
        { key: "delete", label: t("Delete build…", "Xoá build…"), icon: "x" as const, danger: true, onSelect: () => { remove.reset(); setToDelete(version); } },
      ] : []),
    ];
  };

  return (
    <>
      <TopBar crumbs={[project, t("Builds", "Build")]} />
      <div className={["ide blds", inspector.open ? "" : "no-inspector"].join(" ").trim()}>
        <section className="explorer" aria-label={t("Builds", "Build")}>
          <div className="flt">
            <Input icon="filter" placeholder={t("Filter builds and files", "Lọc build và tệp")} value={filter}
              onChange={(e) => setFilter(e.target.value)} />
          </div>
          <div className="scroll">
            <div className="shelf">
              <ProjectTreeHeader project={project} side="dev" what={`${t("Builds", "Build")} · ${builds.data?.length ?? 0}${builds.more.hasMore ? "+" : ""}`}
                meta={builds.data?.length ? `${formatSize(total)}${builds.more.hasMore ? "+" : ""}` : undefined}>
                <HelpPopover title={t("What a build is", "Build là gì")}>{t(
                  "The files one publish sends: one file, several files or a zip, of any type. Never folders. They never change; archives are never unpacked.",
                  "Các file của một lần publish: một file, nhiều file hoặc một zip, mọi loại. Không nhận folder. Không bao giờ bị sửa; file nén không bao giờ được giải nén.")}</HelpPopover>
              </ProjectTreeHeader>
              {builds.isPending ? <Skeleton lines={6} />
                : builds.failed ? <ErrorState error={builds.error} onRetry={() => builds.refetch()} />
                : builds.data?.length === 0 ? (
                  <p className="small muted" style={{ padding: "18px 14px" }}>{t("No builds yet", "Chưa có build")}</p>
                ) : (
                  <Tree label={t("Builds", "Build")} nodes={nodes} filter={filter} selectFolders onSelect={onSelect} menu={menu}
                    selected={selected ? `b:${selected}${file ? `/${file.name}` : ""}` : undefined} />
                )}
            </div>
            <LoadMore {...builds.more} label={t("Load older builds", "Tải build cũ hơn")} />
            {builds.data && builds.data.length > 0 && (
              <p className="xs muted" style={{ padding: "10px 12px" }}>{t("Each publish is one build (one folder). A build takes files, never folders.",
                "Mỗi lần publish là một build (một folder). Build nhận file, không nhận folder.")}</p>
            )}
          </div>
        </section>
        <section className="viewer" aria-label="Build">
          {!selected ? (builds.data?.length === 0
              ? (
                <EmptyState icon="box" title={t("No builds yet", "Chưa có build")}>
                  <p>{t("A build appears here once the dev machine publishes one.", "Build sẽ hiện ở đây khi máy dev publish.")}</p>
                  <p>{t("Publish one file, several files or a zip. A folder: zip it first.",
                    "Publish một file, nhiều file hoặc một file zip. Folder: nén thành zip trước.")}</p>
                  <CopyField iconOnly label={t("Command", "Lệnh")} value="devhub publish-build 1.0.0 out/Setup.exe out/notes.md" />
                </EmptyState>
              )
              : <EmptyState icon="box" title={t("No build selected", "Chưa chọn build")}>{t("Pick a build on the left to see its files and runs.", "Chọn một build bên trái để xem tệp và run.")}</EmptyState>) : detail.isPending ? <Skeleton lines={8} />
            : detail.isError ? <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
            : build && (file
              ? <BuildFileView key={`${build.version}/${file.name}`} project={project} build={build} file={file} />
              : <BuildDetail project={project} build={build} runs={detail.data.runs} canPin={permissions.includes("pin_build")}
                  onFile={(name) => open(build.version, name)} />)}
        </section>
        <InspectorPane open={inspector.open} onClose={inspector.close}>
          {build && file && (
            <div className="isec">
              <KeyValue tight items={[
                [t("Kind", "Loại"), <span className="chip sq">{kindLabel(file.kind, t)}</span>],
                [t("In build", "Trong build"), <button type="button" className="link mono" onClick={() => open(build.version)}>{build.version}</button>],
                [t("Size", "Kích thước"), <span className="mono">{formatSize(file.size)}</span>],
                ["SHA-256", <span className="mono xs" title={file.sha256}>{file.sha256.slice(0, 4)}…{file.sha256.slice(-4)}</span>],
              ]} />
              {file.kind !== "text" && <p className="xs muted" style={{ marginTop: 8 }}>{t("Not read, not searched.", "Không đọc, không tìm trong nội dung.")}</p>}
            </div>
          )}
          {build && !file && (
            <>
              <div className="isec">
                <KeyValue tight items={[
                  [t("Published by", "Publish bởi"), <WhoTag who={build.published_by} />],
                  [t("At", "Lúc"), <time className="mono small" title={absoluteTime(build.created_at, lang)}>{shortTime(build.created_at, lang)}</time>],
                  ["Commit", build.git_commit
                    ? <span className="mono small" title={build.git_commit}>{shortCommit(build.git_commit)}</span>
                    : <span className="mono small">–</span>],
                  [t("Files", "Tệp"), <span className="mono small">{build.revision !== null ? `r${build.revision}` : "–"}</span>],
                  [t("Kept", "Giữ lại"), <span className="small">{build.pinned ? t("pinned", "đã ghim") : t("while among the newest", "khi còn trong nhóm mới nhất")}</span>],
                ]} />
              </div>
              <div className="isec">
                <div className="lbl">{t("Runs on this build", "Run trên build này")}</div>
                {(detail.data?.runs ?? []).length === 0 ? <p className="small muted">{t("No run yet.", "Chưa có run.")}</p>
                  : detail.data?.runs.map((r) => (
                    <button key={r.number} type="button" className="mono small row"
                      style={{ background: "none", border: 0, padding: "3px 0", cursor: "pointer", color: "inherit", width: "100%", whiteSpace: "nowrap", flexWrap: "nowrap", justifyContent: "flex-start" }}
                      onClick={() => navigate(`/p/${project}/runs?run=${r.number}`)}>
                      <span className="muted">{shortDate(r.created_at, lang)}</span><span className="ellip" title={r.name}>{r.name}</span>·
                      <span style={{ color: r.error_count > 0 ? "var(--fail)" : undefined }}>
                        {r.errors_counted ? countOf(r.error_count, t("error", "lỗi"), t("errors", "lỗi")) : "–"}</span>
                    </button>
                  ))}
                {detail.data && build.run_count > detail.data.runs.length && (
                  <p className="xs muted">{t(`${detail.data.runs.length} newest of ${build.run_count}`, `${detail.data.runs.length} run mới nhất trong ${build.run_count}`)}</p>
                )}
              </div>
              <div className="isec">
                <div className="lbl">{t("For an agent", "Cho agent")}</div>
                <pre className="code">devhub pull-build {build.version}</pre>
                <p className="xs muted" style={{ marginTop: 6 }}>{t("Downloads the files and checks each SHA-256.", "Tải tệp về và kiểm tra từng SHA-256.")}</p>
              </div>
            </>
          )}
        </InspectorPane>
      </div>
      <ConfirmDialog open={toDelete !== null} onOpenChange={(next) => { if (!next) setToDelete(null); }} danger icon="x"
        title={t(`Delete build ${toDelete}?`, `Xoá build ${toDelete}?`)} pending={remove.isPending} error={remove.error}
        description={t("The build and its files are removed. Its runs stay, without a build. This cannot be undone.",
          "Build và các tệp của nó bị xoá. Run của build vẫn còn, nhưng không còn gắn build. Không thể hoàn tác.")}
        confirmLabel={t("Delete build", "Xoá build")} pendingLabel={t("Deleting…", "Đang xoá…")}
        onConfirm={() => toDelete && remove.mutate(toDelete, { onSuccess: () => {
          if (toDelete === selected) setParams({}, { replace: true });
          setToDelete(null);
        } })} />
    </>
  );
}
