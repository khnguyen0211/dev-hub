// One file of a build (mockup 005 round 2 builds.html, ?file=): release notes and other text files as lines
// (Markdown rendered, or raw), archives and binaries as their panel with the download and `devhub pull-build`.
import { useState } from "react";
import type { Build } from "../../api/types";
import { useBuildFileLines } from "../../api/use-builds-runs";
import { CodeView } from "../../components/ui/CodeView";
import { ErrorState } from "../../components/ui/ErrorState";
import { FileKindPanel } from "../../components/ui/FileKindPanel";
import { Icon } from "../../components/ui/Icon";
import { Note } from "../../components/ui/Note";
import { Seg } from "../../components/ui/Seg";
import { Skeleton } from "../../components/ui/Skeleton";
import { downloadUrl } from "../../lib/api";
import { useT } from "../../lib/i18n";
import { Markdown } from "../../lib/markdown";

export const buildFileUrl = (project: string, version: string, name: string) => downloadUrl(
  `/api/v1/projects/${encodeURIComponent(project)}/builds/${encodeURIComponent(version)}/files/${encodeURIComponent(name)}`);

export function BuildFileView({ project, build, file }: { project: string; build: Build; file: Build["files"][number] }) {
  const t = useT();
  const text = file.kind === "text";
  const markdown = file.name.toLowerCase().endsWith(".md");
  const [mode, setMode] = useState<"rendered" | "raw">("rendered");
  const lines = useBuildFileLines(project, build.version, file.name, text);
  const href = buildFileUrl(project, build.version, file.name);
  return (
    <>
      <div className="vbar">
        <span className="path" title={`${build.version}/${file.name}`}>{build.version}/<b>{file.name}</b></span>
        <span className="grow" />
        {text && markdown && (
          <Seg mini label={t("View", "Chế độ xem")} value={mode} onChange={setMode}
            options={[{ value: "rendered", label: t("Rendered", "Hiển thị") }, { value: "raw", label: "Raw" }]} />
        )}
        {text && <a className="btn sm icon-only" href={href} download aria-label={t("Download", "Tải về")} title={t("Download", "Tải về")}>
          <Icon name="download" small /></a>}
      </div>
      <div className="scroll">
        {!text ? (
          <FileKindPanel name={file.name} kind={file.kind === "archive" ? "archive" : "binary"} size={file.size} sha256={file.sha256}
            href={href} pullCommand={`devhub pull-build ${build.version}`} />
        ) : lines.isPending ? <Skeleton lines={10} />
          : lines.isError ? <ErrorState error={lines.error} onRetry={() => lines.refetch()} />
          : (
            <>
              {lines.data.truncated && <div style={{ padding: "10px 14px 0" }}><Note tone="wait">{t(
                "Long file: the first 4000 lines are shown; download it for the rest.",
                "Tệp dài: hiển thị 4000 dòng đầu; tải về để xem hết.")}</Note></div>}
              {markdown && mode === "rendered"
                ? <article className="doc"><Markdown source={lines.data.lines.map((l) => l.text).join("\n")} /></article>
                : <CodeView label={file.name} lines={lines.data.lines} markLevels={false} />}
            </>
          )}
      </div>
    </>
  );
}
