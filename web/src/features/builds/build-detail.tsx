// Middle pane of Builds: path bar with pin, the chain commit → files revision → build → runs, the build files
// with SHA-256 and download, and the notes (stored text, rendered as text).
import { useNavigate } from "react-router";
import type { Build, Run } from "../../api/types";
import { usePinBuild } from "../../api/use-builds-runs";
import { WhoTag } from "../../components/ui/WhoTag";
import { Button } from "../../components/ui/Button";
import { Icon } from "../../components/ui/Icon";
import { absoluteTime, countOf, formatSize, shortCommit, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { buildFileUrl } from "./build-file-view";
import { kindLabel } from "../../components/ui/FileKindPanel";

export function BuildDetail({ project, build, runs, canPin, onFile }: {
  project: string; build: Build; runs: Run[]; canPin: boolean; onFile: (name: string) => void;
}) {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const pin = usePinBuild(project);
  const fileUrl = (name: string) => buildFileUrl(project, build.version, name);
  return (
    <>
      <div className="vbar">
        <span className="path" title={build.version}>builds/<b>{build.version}</b></span>
        <WhoTag who={build.published_by} />
        <time className="mono xs muted" title={absoluteTime(build.created_at, lang)}>{shortTime(build.created_at, lang)}</time>
        <span className="grow" />
        {canPin && (
          <Button size="sm" icon={build.pinned ? "lock" : undefined} disabled={pin.isPending}
            onClick={() => pin.mutate({ version: build.version, pinned: !build.pinned })}>
            {build.pinned ? t("Unpin", "Bỏ ghim") : t("Pin", "Ghim")}
          </Button>
        )}
        {build.files.length === 1 && (
          <a className="btn sm ink" href={fileUrl(build.files[0]!.name)} download>
            <Icon name="download" small />{t("Download", "Tải về")}
          </a>
        )}
      </div>
      <div className="scroll">
        <div className="bview">
          <div className="chain dev-c">
            <div>
              <span className="lbl">Commit</span>
              {build.git_commit ? <b title={build.git_commit}>{shortCommit(build.git_commit)}</b> : <b>–</b>}
            </div>
            <div>
              <span className="lbl">{t("Files", "Tệp")}</span>
              {build.revision !== null ? (
                <b><button type="button" className="link mono" onClick={() => navigate(`/p/${project}/files?revision=${build.revision}`)}>
                  r{build.revision}
                </button></b>
              ) : <b>–</b>}
              <span className="xs muted">{t("revision at publish time", "revision lúc publish")}</span>
            </div>
            <div>
              <span className="lbl">Build</span><b title={build.version}>{build.version}</b>
              <span className="xs muted">{countOf(build.files.length, t("file", "tệp"), t("files", "tệp"))} ·{formatSize(build.files.reduce((n, f) => n + f.size, 0))}</span>
            </div>
            <div style={runs.length > 0 ? { boxShadow: "inset 0 3px var(--test)" } : undefined}>
              <span className="lbl">Runs</span>
              {runs.length === 0 ? <b>–</b> : runs.slice(0, 3).map((r) => (
                <b key={r.number} title={r.name}><button type="button" className="link mono"
                  onClick={() => navigate(`/p/${project}/runs?run=${r.number}`)}>{r.name}</button></b>
              ))}
            </div>
          </div>
          <section className="panel"><div className="panel-flush">
            <table className="tbl" aria-label={t("Build files", "Tệp của build")}>
              <thead><tr><th>{t("File", "Tệp")}</th><th>{t("Kind", "Loại")}</th><th>{t("Size", "Kích thước")}</th><th className="sha">SHA-256</th><th /></tr></thead>
              <tbody>
                {build.files.map((f) => (
                  <tr key={f.name}>
                    <td className="mono name"><button type="button" className="link mono" onClick={() => onFile(f.name)}>{f.name}</button></td>
                    <td className="xs muted">{kindLabel(f.kind, t)}</td>
                    <td className="mono small">{formatSize(f.size)}</td>
                    <td className="mono xs sha" title={f.sha256}>{f.sha256.slice(0, 4)}…{f.sha256.slice(-4)}</td>
                    <td style={{ textAlign: "right" }}>
                      <a className="btn sm ghost icon-only" href={fileUrl(f.name)} download aria-label={`${t("Download", "Tải về")} ${f.name}`}>
                        <Icon name="download" small />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div></section>
          <section className="panel">
            <div className="panel-h"><span className="lbl">{t("Notes", "Ghi chú")}</span></div>
            <div className="panel-b small" style={{ whiteSpace: "pre-wrap" }}>
              {build.notes || <span className="muted">{t("No notes.", "Không có ghi chú.")}</span>}
            </div>
          </section>
        </div>
      </div>
    </>
  );
}

/** "text", "archive", "binary" in the reader's language. */
