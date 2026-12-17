// Left pane of Runs (mockup runs.html): runs grouped by day as a tree; the open run lists its files, with a
// marker on files nobody has pulled yet. Filters: all, with errors, not pulled, and one build.
import type { Build, Run } from "../../api/types";
import { Icon } from "../../components/ui/Icon";
import { Seg } from "../../components/ui/Seg";
import { formatSize, shortDate } from "../../lib/format";
import { useI18n } from "../../lib/i18n";

export type Show = "all" | "errors" | "not_pulled";

/** "1.4.2-rc4" → "rc4": the build tag the mockup shows next to a run. */
const tag = (version: string) => version.slice(version.lastIndexOf("-") + 1);

export function RunsExplorer({ runs, placeholder, builds, show, onShow, build, onBuild, open, detail, file, onRun, onFile }: {
  runs: Run[]; placeholder?: React.ReactNode; builds: Build[]; show: Show; onShow: (s: Show) => void; build: string; onBuild: (b: string) => void;
  open?: number; detail?: Run; file?: string; onRun: (n: number) => void; onFile: (name: string) => void;
}) {
  const { t, lang } = useI18n();
  const groups = new Map<string, Run[]>();
  for (const run of runs) {
    const day = shortDate(run.created_at, lang);
    groups.set(day, [...(groups.get(day) ?? []), run]);
  }
  const key = (e: React.KeyboardEvent, action: () => void) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); action(); }
  };
  return (
    <>
      <div className="flt" style={{ flexDirection: "column" }}>
        <Seg mini label={t("Show", "Hiển thị")} value={show} onChange={onShow} options={[
          { value: "all", label: t("All", "Tất cả") }, { value: "errors", label: t("With errors", "Có lỗi") },
          { value: "not_pulled", label: t("Not pulled", "Chưa kéo") }]} />
        <select className="input" value={build} onChange={(e) => onBuild(e.target.value)} aria-label="Build">
          <option value="">{t("Every build", "Mọi build")}</option>
          {builds.map((b) => <option key={b.version} value={b.version}>{b.version}</option>)}
        </select>
      </div>
      <div className="scroll">
        {placeholder ?? <ul className="tree" role="tree" aria-label="Runs">
          {[...groups].map(([day, list]) => (
            <li key={day} role="none">
              <div className="grp">{day}</div>
              <ul className="tree" role="group">
                {list.map((run) => (
                  <li key={run.number} role="treeitem" aria-expanded={run.number === open} aria-selected={run.number === open}>
                    <div className={run.number === open ? "f click on" : "f click"} tabIndex={0}
                      onClick={() => onRun(run.number)} onKeyDown={(e) => key(e, () => onRun(run.number))}>
                      <Icon name="folder" small /><span className="ellip">{run.name}</span>
                      <span className={run.build ? "tag" : "tag none"}>{run.build ? tag(run.build) : t("no build", "không build")}</span>
                      <span className="sz" style={{ color: run.error_count > 0 ? "var(--fail)" : undefined }}>{run.error_count} err</span>
                    </div>
                    {run.number === open && detail && (
                      <ul className="tree" role="group">
                        {detail.files.map((f) => (
                          <li key={f.name} role="treeitem" aria-selected={f.name === file}>
                            <div className={f.name === file ? "f click on" : "f click"} style={{ ["--d" as string]: 1 }} tabIndex={0}
                              onClick={() => onFile(f.name)} onKeyDown={(e) => key(e, () => onFile(f.name))}>
                              {detail.pulled_by.length === 0 && <span className="nw" title={t("Not pulled yet", "Chưa ai kéo về")} />}
                              <span className="ellip">{f.name}</span>
                              <span className="sz">{formatSize(f.size)}</span>
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>}
      </div>
    </>
  );
}
