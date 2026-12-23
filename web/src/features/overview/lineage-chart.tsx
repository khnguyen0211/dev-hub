// The lineage chart (mockup signature): three lanes on one time axis, revisions → builds → runs, with a line
// from each build to the revision it was published at and from each run to its build. Click opens the record.
import { useNavigate } from "react-router";
import type { Overview } from "../../api/types";
import { countOf, shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";

const W = 1100;
const LANES = { files: 72, builds: 152, runs: 232 };
const LEFT = 110;

type Placed<T> = { item: T; x: number };

/** A name under a run may have 200 characters; the whole one is in the run's own tooltip. */
const shortName = (name: string) => (name.length > 28 ? `${name.slice(0, 27)}…` : name);

/** Items keep their time order but never overlap: x is the larger of the time position and previous x + gap. */
function place<T extends { created_at: string }>(items: T[], gap: number, min: number, span: number): Placed<T>[] {
  let last = -Infinity;
  return items.map((item) => {
    const ideal = LEFT + 30 + ((new Date(item.created_at).getTime() - min) / span) * (W - LEFT - 90);
    last = Math.max(ideal, last + gap);
    return { item, x: last };
  });
}

export function LineageChart({ project, lineage }: { project: string; lineage: Overview["lineage"] }) {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const times = [...lineage.revisions, ...lineage.builds, ...lineage.runs].map((x) => new Date(x.created_at).getTime());
  if (times.length === 0) return <p className="muted small" style={{ padding: 14 }}>{t("Nothing yet.", "Chưa có gì.")}</p>;
  const min = Math.min(...times);
  const span = Math.max(Math.max(...times) - min, 1);
  const revs = place(lineage.revisions, 56, min, span);
  const builds = place(lineage.builds, 84, min, span);
  const runs = place(lineage.runs, 34, min, span);
  const revX = new Map(revs.map((r) => [r.item.number, r.x]));
  const buildX = new Map(builds.map((b) => [b.item.version, b.x]));
  const width = Math.max(W, ...[...revs, ...builds, ...runs].map((p) => p.x + 70));
  const go = (to: string) => navigate(`/p/${project}/${to}`);
  const open = (to: string) => ({
    className: "it", tabIndex: 0, role: "link" as const,
    onClick: () => go(to),
    onKeyDown: (e: React.KeyboardEvent) => { if (e.key === "Enter") go(to); },
  });
  const lastRun = runs[runs.length - 1];
  const failedRun = [...runs].reverse().find((r) => r.item.status === "fail");
  // Two names side by side need about 7 px per character; with less room only the failed run is named.
  const namesFit = !failedRun || !lastRun
    || Math.abs(lastRun.x - failedRun.x) > 3.5 * (shortName(lastRun.item.name).length + shortName(failedRun.item.name).length) + 8;
  const newestRev = revs[revs.length - 1]?.item.number;
  const newestBuild = builds[builds.length - 1]?.item.version;
  // Day ticks: one per local midnight in range (at most 14, else every other day and so on).
  const days: { x: number; label: string }[] = [];
  const first = new Date(min);
  first.setHours(0, 0, 0, 0);
  const dayCount = Math.ceil((min + span - first.getTime()) / 86_400_000) + 1;
  const step = Math.max(1, Math.ceil(dayCount / 14));
  for (let d = 0; d < dayCount; d += step) {
    const at = new Date(first);
    at.setDate(first.getDate() + d);
    // The first day's midnight is usually before the first item: its label goes at the left edge.
    const x = Math.max(LEFT + 30, LEFT + 30 + ((at.getTime() - min) / span) * (W - LEFT - 90));
    if (x <= width - 20 && !days.some((day) => Math.abs(day.x - x) < 60)) {
      days.push({ x, label: at.toLocaleDateString(lang === "vi" ? "vi-VN" : "en-US", { month: "short", day: "2-digit" }) });
    }
  }

  return (
    <div style={{ overflowX: "auto" }}>
      <svg className="lin" width={width} height={276} role="img"
        aria-label={t("Lineage: revisions, builds and runs", "Phả hệ: revision, build và run")}>
        {days.map((day) => (
          <g key={day.label}>
            <line x1={day.x} x2={day.x} y1={30} y2={LANES.runs + 14} stroke="var(--line)" strokeDasharray="2 4" />
            <text className="day" x={day.x} y={22} textAnchor="middle">{day.label}</text>
          </g>
        ))}
        {Object.entries(LANES).map(([lane, y]) => (
          <g key={lane}>
            <line x1={LEFT} x2={width - 10} y1={y} y2={y} stroke="var(--line)" />
            <text className="lane" x={14} y={y + 4}>
              {lane === "files" ? t("FILES", "TỆP") : lane === "builds" ? t("BUILDS", "BẢN BUILD") : t("RUNS", "LẦN CHẠY")}
            </text>
          </g>
        ))}
        {builds.map(({ item, x }) => item.revision !== null && revX.has(item.revision) && (
          <line key={`bl-${item.version}`} x1={x} y1={LANES.builds - 11} x2={revX.get(item.revision)} y2={LANES.files + 11}
            stroke="var(--dev)" strokeDasharray="4 3" />
        ))}
        {runs.map(({ item, x }) => item.build && buildX.has(item.build) && (
          <line key={`rl-${item.number}`} x1={x} y1={LANES.runs - 9} x2={buildX.get(item.build)} y2={LANES.builds + 11}
            stroke={item.status === "fail" ? "var(--fail)" : "var(--test)"} />
        ))}
        {revs.map(({ item, x }) => (
          <g key={`r${item.number}`} {...open(`files?revision=${item.number}`)}>
            <title>{`r${item.number} · ${item.author} · ${countOf(item.file_count, t("file", "tệp"), t("files", "tệp"))} · ${shortTime(item.created_at, lang)}`}</title>
            <rect x={x - 18} y={LANES.files - 11} width={36} height={22} strokeWidth={1.5} stroke="var(--dev)"
              fill={item.number === newestRev ? "var(--dev)" : "var(--dev-soft)"} />
            <text x={x} y={LANES.files + 4} textAnchor="middle" style={item.number === newestRev ? { fill: "var(--surface)" } : undefined}>r{item.number}</text>
          </g>
        ))}
        {builds.map(({ item, x }) => (
          <g key={`b${item.version}`} {...open(`builds?version=${encodeURIComponent(item.version)}`)}>
            <title>{`${item.version} · r${item.revision ?? "–"} · ${shortTime(item.created_at, lang)}`}</title>
            <rect x={x - 36} y={LANES.builds - 11} width={72} height={22} fill="var(--surface)" stroke="var(--ink)" strokeWidth={item.version === newestBuild ? 2.5 : 1.5} />
            <text x={x} y={LANES.builds + 4} textAnchor="middle">
              {item.version.length > 10 ? item.version.slice(-10) : item.version}
            </text>
          </g>
        ))}
        {runs.map(({ item, x }) => {
          const tone = item.status === "fail" ? "fail" : item.status === "pass" ? "pass" : "wait";
          return (
            <g key={`n${item.number}`} {...open(`runs?run=${item.number}`)}>
              <title>{`#${item.number} ${item.name} · ${item.status} · ${countOf(item.error_count, t("error", "lỗi"), t("errors", "lỗi"))}`}</title>
              <rect x={x - 9} y={LANES.runs - 9} width={18} height={18} strokeWidth={1.75}
                fill={`var(--${tone}-soft)`} stroke={`var(--${tone})`} />
            </g>
          );
        })}
        {failedRun && (
          <text x={failedRun.x} y={LANES.runs + 28} textAnchor="middle" style={{ fill: "var(--fail)" }}>{shortName(failedRun.item.name)}</text>
        )}
        {lastRun && lastRun !== failedRun && namesFit && (
          <text x={lastRun.x} y={LANES.runs + 28} textAnchor="middle" fill="var(--muted)">{shortName(lastRun.item.name)}</text>
        )}
      </svg>
    </div>
  );
}
