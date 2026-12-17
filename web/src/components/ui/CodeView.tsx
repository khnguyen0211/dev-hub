// Numbered text lines (files and logs), rendered as text only, never HTML (rule web.md). Error lines are
// marked, grep matches highlighted. Mockup `.logv`.
import type { ReactNode } from "react";

export type CodeLine = { n: number; text: string };

const ERROR = /\b(ERROR|FATAL|Exception|Traceback)\b/;
const WARN = /\bWARN(ING)?\b/;

function highlight(text: string, needle?: string): ReactNode {
  if (!needle) return text;
  const lower = text.toLowerCase();
  const target = needle.toLowerCase();
  const parts: ReactNode[] = [];
  let from = 0;
  let at = lower.indexOf(target);
  while (at >= 0) {
    parts.push(text.slice(from, at), <mark key={at}>{text.slice(at, at + target.length)}</mark>);
    from = at + target.length;
    at = lower.indexOf(target, from);
  }
  parts.push(text.slice(from));
  return parts;
}

export function CodeView({ lines, highlightText, markLevels = true, label }: {
  lines: CodeLine[]; highlightText?: string; markLevels?: boolean; label: string;
}) {
  return (
    <div className="logv" role="region" aria-label={label}>
      {lines.map((line, index) => {
        // A gap marker where the shown lines skip numbers (filtered or paged logs).
        const previous = index > 0 ? lines[index - 1]!.n : 0;
        const gap = previous > 0 && line.n > previous + 1;
        const level = markLevels ? (ERROR.test(line.text) ? "err" : WARN.test(line.text) ? "warn" : undefined) : undefined;
        return (
          <div key={line.n} style={{ display: "contents" }}>
            {gap ? <div className="sep">⋯</div> : null}
            <div className={level} data-line={line.n}>
              <span className="ln">{line.n}</span>
              <span>{highlight(line.text, highlightText)}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
