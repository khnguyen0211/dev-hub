import { ProjectMachineTag } from "../../components/project-machine-tag";
// Right pane of Files: details, file versions (pick one to view it), the folder's description and types, and
// the Markdown outline.
import type { FileEntry, Folder } from "../../api/types";
import { useLines, useVersions } from "../../api/use-files";
import { KeyValue } from "../../components/ui/KeyValue";
import { Skeleton } from "../../components/ui/Skeleton";
import { absoluteTime, formatSize, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { headings } from "../../lib/markdown";

export function FileInspector({ project, file, folder, version, onVersion }: {
  project: string; file?: FileEntry; folder?: Folder; version?: number; onVersion: (v: number | undefined) => void;
}) {
  const { t, lang } = useI18n();
  const versions = useVersions(project, file?.path);
  const lines = useLines(project, file?.path, version ?? file?.version, Boolean(file?.is_text && file.path.endsWith(".md")));
  const outline = lines.data ? headings(lines.data.lines.map((l) => l.text).join("\n")) : [];
  if (!file) return <div className="isec muted small">{t("No file selected.", "Chưa chọn tệp.")}</div>;
  return (
    <>
      <div className="isec">
        <div className="lbl">{t("Details", "Chi tiết")}</div>
        <KeyValue tight items={[
          [t("Folder", "Thư mục"), <span className="mono">{folder?.path || "(root)"}/</span>],
          [t("Version", "Phiên bản"), <span className="mono">{file.version} · r{file.revision}</span>],
          [t("Pushed by", "Đẩy bởi"), <span className="row" style={{ gap: 6 }}><ProjectMachineTag name={file.pushed_by} />
            <time className="mono xs muted" title={absoluteTime(file.pushed_at, lang)}>{shortTime(file.pushed_at, lang)}</time></span>],
          [t("Size", "Kích thước"), <span className="mono">{formatSize(file.size)}</span>],
          ["SHA-256", <span className="mono xs ellip" style={{ display: "block" }} title={file.sha256}>{file.sha256.slice(0, 16)}…</span>],
        ]} />
      </div>
      <div className="isec">
        <div className="lbl">{t("File versions", "Các phiên bản")}</div>
        {versions.isPending ? <Skeleton lines={3} /> : (versions.data ?? []).map((v) => (
          <button key={v.version} type="button" className={(version ?? file.version) === v.version ? "vrow cur" : "vrow"}
            style={{ width: "100%", background: "none", border: 0, textAlign: "left", cursor: "pointer", font: "inherit", color: "inherit" }}
            onClick={() => onVersion(v.version === file.version ? undefined : v.version)} disabled={v.deleted}>
            <b>{v.version}</b>
            <span className="muted">r{v.revision} · {shortTime(v.pushed_at, lang)} · {v.pushed_by}</span>
            <span className="d">{v.deleted ? t("deleted", "đã xoá") : formatSize(v.size)}</span>
          </button>
        ))}
      </div>
      {folder && (
        <div className="isec">
          <div className="lbl">{t("Folder description (owner)", "Mô tả thư mục (owner)")}</div>
          <p className="small" style={{ color: "var(--ink-2)" }}>{folder.description || t("No description.", "Chưa có mô tả.")}</p>
          <p className="xs muted mono" style={{ marginTop: 6 }}>
            {folder.allowed_extensions.length ? folder.allowed_extensions.join(" · ") : t("any file type", "mọi loại tệp")}
            {folder.is_open ? ` · ${t("open to members", "member được tạo thư mục con")}` : ""}
          </p>
        </div>
      )}
      {outline.length > 0 && (
        <div className="isec outline">
          <div className="lbl">{t("Outline", "Mục lục")}</div>
          {outline.map((h) => (
            <a key={h.id} href={`#${h.id}`} style={{ ["--d" as string]: h.level - 1 }}
              onClick={(e) => { e.preventDefault(); document.getElementById(h.id)?.scrollIntoView({ behavior: "smooth" }); }}>
              {h.text}
            </a>
          ))}
        </div>
      )}
    </>
  );
}
