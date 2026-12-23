// The viewer of a run with no file open (a click on the run in the tree): its summary and its files, each one a click
// from opening as a tab. Files are never opened for the person: a run can hold dozens.
import type { Run } from "../../api/types";
import { Icon } from "../../components/ui/Icon";
import { kindLabel } from "../../components/ui/FileKindPanel";
import { countOf, formatSize } from "../../lib/format";
import { useT } from "../../lib/i18n";

export function RunOverview({ run, onOpen }: { run: Run; onOpen: (name: string) => void }) {
  const t = useT();
  return (
    <div className="scroll">
      <div className="bview reveal">
        <div className="col" style={{ gap: 4 }}>
          <div className="lbl">{t("Run", "Run")} #{run.number}</div>
          <h1 className="mono" style={{ fontSize: 20 }}>{run.name}</h1>
          {run.summary && <p className="small muted" style={{ whiteSpace: "pre-wrap", maxWidth: 720 }}>{run.summary}</p>}
        </div>
        <p className="small muted">{t("Open a file to read it:", "Mở một tệp để đọc:")}</p>
        <div className="panel">
          {run.files.map((f) => (
            <button key={f.name} type="button" className="vrow filerow open-file" onClick={() => onOpen(f.name)}
              style={{ gridTemplateColumns: "18px 1fr auto auto", padding: "9px 14px" }}>
              <Icon name={f.kind === "text" ? "file" : "box"} small />
              <span className="mono small ellip" title={f.name}>{f.name}</span>
              <span className="d muted">{formatSize(f.size)}{f.line_count !== null ? ` · ${countOf(f.line_count, t("line", "dòng"), t("lines", "dòng"))}` : ` · ${kindLabel(f.kind, t)}`}</span>
              {f.error_count > 0 ? <span className="chip fail sq mono">{f.error_count} err</span> : <span />}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
