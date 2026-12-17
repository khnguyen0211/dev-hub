import { ProjectMachineTag } from "../../components/project-machine-tag";
// Middle pane of Files: path bar, Rendered / Raw switch for Markdown, numbered lines for other text, and a
// download for binaries. Stored text is rendered as React text only (lib/markdown.tsx, CodeView).
import { useState } from "react";
import type { FileEntry } from "../../api/types";
import { useLines } from "../../api/use-files";
import { CodeView } from "../../components/ui/CodeView";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Note } from "../../components/ui/Note";
import { Seg } from "../../components/ui/Seg";
import { Skeleton } from "../../components/ui/Skeleton";
import { downloadUrl } from "../../lib/api";
import { formatSize } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { Markdown } from "../../lib/markdown";

export function FileViewer({ project, file, version }: { project: string; file?: FileEntry; version?: number }) {
  const t = useT();
  const isMarkdown = Boolean(file?.path.toLowerCase().endsWith(".md"));
  const [mode, setMode] = useState<"rendered" | "raw">("rendered");
  const lines = useLines(project, file?.path, version ?? file?.version, Boolean(file?.is_text));
  if (!file) {
    return <EmptyState icon="file" title={t("Pick a file", "Chọn một tệp")}>{t("The tree shows the project at the chosen revision.", "Cây thư mục là dự án tại revision đã chọn.")}</EmptyState>;
  }
  const cut = file.path.lastIndexOf("/");
  const href = downloadUrl(`/api/v1/projects/${encodeURIComponent(project)}/files/raw`, { path: file.path, version: version ?? file.version });
  return (
    <>
      <div className="vbar">
        <span className="path">{file.path.slice(0, cut + 1)}<b>{file.path.slice(cut + 1)}</b></span>
        <span className="chip mono">v{version ?? file.version}</span>
        <ProjectMachineTag name={file.pushed_by} />
        <span className="grow" />
        {isMarkdown && file.is_text && (
          <Seg mini label={t("View", "Chế độ xem")} value={mode} onChange={setMode}
            options={[{ value: "rendered", label: t("Rendered", "Hiển thị") }, { value: "raw", label: "Raw" }]} />
        )}
        <a className="btn sm icon-only" href={href} download aria-label={t("Download", "Tải về")} title={t("Download", "Tải về")}>
          <Icon name="download" small />
        </a>
      </div>
      <div className="scroll">
        {!file.is_text ? (
          <EmptyState icon="download" title={t("Binary file", "Tệp nhị phân")}>
            {formatSize(file.size)} · {file.content_type}. <a href={href} download>{t("Download it", "Tải về")}</a>
          </EmptyState>
        ) : lines.isPending ? <Skeleton lines={10} />
          : lines.isError ? <ErrorState error={lines.error} onRetry={() => lines.refetch()} />
          : (
            <>
              {lines.data.truncated && <div style={{ padding: "10px 14px 0" }}><Note tone="wait">{t("Long file: the first 4000 lines are shown; download it for the rest.", "Tệp dài: hiển thị 4000 dòng đầu; tải về để xem hết.")}</Note></div>}
              {isMarkdown && mode === "rendered"
                ? <article className="doc"><Markdown source={lines.data.lines.map((l) => l.text).join("\n")} /></article>
                : <CodeView label={file.path} lines={lines.data.lines} markLevels={false} />}
            </>
          )}
      </div>
    </>
  );
}
