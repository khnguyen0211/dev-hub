// Content of the details pane of Runs: who pushed the run, environment, summary, the agent call and its files
// (a click on a file opens it as a tab).
import type { Run } from "../../api/types";
import { KeyValue } from "../../components/ui/KeyValue";
import { WhoTag } from "../../components/ui/WhoTag";
import { kindLabel } from "../../components/ui/FileKindPanel";
import { absoluteTime, countOf, formatSize, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";

export function RunInspector({ project, run, active, onOpen }: {
  project: string; run: Run; active?: Run["files"][number]; onOpen: (name: string) => void;
}) {
  const { t, lang } = useI18n();
  return (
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
        {active?.kind === "text" ? <>
          <pre className="code">{`read_run_log(project="${project}",
  run=${run.number}, file="${active.name}",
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
          <button key={f.name} type="button" className={f.name === active?.name ? "vrow filerow on" : "vrow filerow"}
            style={{ gridTemplateColumns: "1fr auto" }} onClick={() => onOpen(f.name)} title={f.name}>
            <span className="mono small ellip">{f.name}</span>
            <span className="d">{formatSize(f.size)}{f.line_count !== null ? ` · ${countOf(f.line_count, t("line", "dòng"), t("lines", "dòng"))}` : ` · ${kindLabel(f.kind, t)}`}</span>
          </button>
        ))}
      </div>
    </>
  );
}
