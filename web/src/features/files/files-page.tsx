// Files (mockup files.html): explorer at a revision | viewer | inspector, with full-text search in the top bar.
// The revision and the open file live in the URL (?revision=&path=), so links from Overview and Builds land here.
import { useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "react-router";
import { useFolders, useProject } from "../../api/use-projects";
import { useRevisions, useSearch, useTree } from "../../api/use-files";
import { TopBar } from "../../components/layout/TopBar";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { HelpPopover } from "../../components/ui/HelpPopover";
import { InspectorPane, useInspector } from "../../components/ui/InspectorPane";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { Skeleton } from "../../components/ui/Skeleton";
import { ProjectTreeHeader } from "../../components/ui/ProjectTreeHeader";
import { Tree } from "../../components/ui/Tree";
import { formatSize } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { treeFromPaths } from "../../lib/tree-model";
import { useFileActions } from "./file-actions";
import { FileInspector } from "./file-inspector";
import { FileViewer } from "./file-viewer";

export function FilesPage() {
  const { project = "" } = useParams();
  const t = useT();
  const [params, setParams] = useSearchParams();
  const revision = params.get("revision") ? Number(params.get("revision")) : undefined;
  const path = params.get("path") ?? undefined;
  const version = params.get("version") ? Number(params.get("version")) : undefined;
  const [filter, setFilter] = useState("");
  const [query, setQuery] = useState("");
  const tree = useTree(project, revision);
  const folders = useFolders(project);
  const settings = useProject(project);
  const revisions = useRevisions(project);
  const search = useSearch(project, query, revision);
  const update = (next: Record<string, string | undefined>) => {
    const merged = new URLSearchParams(params);
    for (const [key, value] of Object.entries(next)) if (value === undefined) merged.delete(key); else merged.set(key, value);
    setParams(merged, { replace: true });
  };
  const files = useMemo(() => tree.data?.files ?? [], [tree.data]);
  // With no file in the URL, open the project's README or its first Markdown file, as the mockup does.
  const fallback = files.find((f) => /^readme\.md$/i.test(f.path)) ?? files.find((f) => f.path.endsWith(".md")) ?? files[0];
  useEffect(() => {
    if (!path && fallback) update({ path: fallback.path });
  }, [path, fallback]); // eslint-disable-line react-hooks/exhaustive-deps
  const file = files.find((f) => f.path === path);
  const folderOf = (p: string) => p.slice(0, Math.max(p.lastIndexOf("/"), 0));
  const folder = file ? folders.data?.find((f) => f.path === folderOf(file.path)) : undefined;
  // A lock on every folder when pushes may not create folders; "new · rN" on folders the newest push created.
  const locked = settings.data?.push_creates_folders === false;
  const newest = revisions.data?.revisions.reduce((n, r) => Math.max(n, r.number), 0);
  const nodes = useMemo(() => treeFromPaths(folders.data ?? [],
    files.map((f) => ({ path: f.path, size: formatSize(f.size), kind: f.kind })),
    { locked, newestRevision: newest, newText: (r) => t(`new · r${r}`, `mới · r${r}`) }), [folders.data, files, locked, newest, t]);
  const folderCount = (folders.data ?? []).filter((f) => f.path).length;

  const inspector = useInspector(path);
  const actions = useFileActions({
    project, folders: folders.data ?? [], permissions: settings.data?.permissions ?? [], selected: path,
    onSelect: (next) => update({ path: next, version: undefined }),
    onDetails: (p) => { update({ path: p, version: undefined }); inspector.show(); },
  });

  return (
    <>
      <TopBar crumbs={[project, t("Files", "Tệp")]}>
        <div className="gsearch" style={{ position: "relative" }}>
          <Input icon="search" placeholder={t("Search inside project files", "Tìm trong tệp dự án")} value={query}
            onChange={(e) => setQuery(e.target.value)} aria-label={t("Search", "Tìm")} />
          {query.trim().length >= 2 && (
            <div className="pop search-hits" style={{ position: "absolute", top: 34, left: 0, width: "100%", padding: 0, maxHeight: 360, overflow: "auto" }}>
              {search.isPending ? <Skeleton lines={2} /> : (search.data?.hits ?? []).length === 0
                ? <p className="small muted" style={{ padding: 10 }}>{t("No match.", "Không tìm thấy.")}</p>
                : search.data?.hits.map((hit) => (
                  <a key={`${hit.path}:${hit.line}`} href="#" onClick={(e) => { e.preventDefault(); update({ path: hit.path, version: undefined }); setQuery(""); }}>
                    <span className="mono xs muted">{hit.path}:{hit.line}</span><br />{hit.text}
                  </a>
                ))}
            </div>
          )}
        </div>
      </TopBar>
      <div className={inspector.open ? "ide" : "ide no-inspector"}>
        <section className="explorer" aria-label={t("Explorer", "Cây thư mục")}>
          <div className="flt">
            <Input icon="filter" placeholder={t("Filter by name", "Lọc theo tên")} value={filter} onChange={(e) => setFilter(e.target.value)} />
          </div>
          <ProjectTreeHeader project={project} side="dev">
            <select className="sel" aria-label={t("Revision", "Revision")} value={revision ?? ""}
              onChange={(e) => update({ revision: e.target.value || undefined, version: undefined })}>
              <option value="">{tree.data && !revision ? `r${tree.data.revision}` : t("newest", "mới nhất")}</option>
              {(revisions.data?.revisions ?? []).map((r) => <option key={r.number} value={r.number}>r{r.number} · {r.author}</option>)}
              {revisions.data?.truncated && <option disabled>{t("older revisions: open them from a build", "revision cũ hơn: mở từ một build")}</option>}
            </select>
            <HelpPopover title={t("Revisions", "Revision")}>{t(
              "Every accepted push makes one revision. Pick an older one to see the files as they were then.",
              "Mỗi lần push được nhận tạo một revision. Chọn revision cũ để xem tệp như lúc đó.")}</HelpPopover>
          </ProjectTreeHeader>
          <div className="scroll">
            {tree.isPending ? <Skeleton lines={8} />
              : tree.isError ? <ErrorState error={tree.error} onRetry={() => tree.refetch()} />
              : files.length === 0 && folderCount === 0
                ? <EmptyState icon="files" title={t("No files yet", "Chưa có tệp")}><code>devhub push</code></EmptyState>
                : <Tree label={t("Project files", "Tệp dự án")} nodes={nodes} selected={path} filter={filter}
                    onSelect={(p, node) => { if (node.kind === "file") update({ path: p, version: undefined }); }}
                    menu={actions.menu} onMove={actions.onMove} />}
            {tree.data?.truncated && <Note>{t(
              "Only the first 20,000 files are shown. Use the search to find others.",
              "Chỉ hiện 20.000 tệp đầu tiên. Dùng ô tìm kiếm để tìm tệp khác.")}</Note>}
          </div>
        </section>
        <section className="viewer" aria-label={t("Viewer", "Xem tệp")}>
          <FileViewer project={project} file={file} version={version} />
        </section>
        <InspectorPane open={inspector.open} onClose={inspector.close}>
          <FileInspector project={project} file={file} folder={folder} version={version}
            onVersion={(v) => update({ version: v === undefined ? undefined : String(v) })} />
        </InspectorPane>
      </div>
      {actions.dialogs}
    </>
  );
}
