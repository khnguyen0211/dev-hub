// The error-line rule of the server (server/app/shared/error_lines.py, ADR 0027), so a line the viewer marks is a line a
// run counts. Both test suites read server/tests/fixtures/error_lines.json.
const LOOKED_AT = 4000;
const HINT = /error|fatal|critical|exception|failed|traceback/i;
// "0 ERROR found", "ERROR: 0": counted and none. A 0 may also be a channel or a core before the level ("Axis 0 ERROR
// stalled"), so it counts as none only when nothing else follows, or another counter does.
const COUNTER = String.raw`(?:warn(?:ing)?s?|pass(?:ed)?|fail(?:ed|ures?)?|errors?|exceptions?|fatals?|criticals?|skipped|info|total)`;
const NOTHING_MORE = String.raw`\s{0,3}(?:$|[)\]}]|\.\s{0,3}$|[,;|/]\s{0,3}(?:\d|no\b)|[,;|/]?\s{0,3}${COUNTER}\s{0,3}[:=]\s{0,3}\d)`;
const ZERO = new RegExp(
  String.raw`\b(?:no|zero|without)\s+(?:errors?|fatals?|exceptions?|failed|failures?)\b` +
    String.raw`|(?<![\w.])0\s+(?:error|fatal|critical|exception|failed)(?:\(s\)|\b)(?=\s{0,3}found\b|${NOTHING_MORE})` +
    String.raw`|\b(?:error|fatal|critical|exception|failed)\s*[:=]\s*0\b(?=${NOTHING_MORE})`,
  "gi",
);
// Several expressions instead of one: inline flags such as (?i:…) are not in every browser.
const MARKS = [
  /\b(?:ERROR|FATAL|CRITICAL|EXCEPTION|FAILED|Traceback)\b|Exception\b|(?<=[a-z0-9])Error\b/,
  /[[(<|]\s*(?:error|fatal|critical)\s*[\])>|]/i,
  /\b(?:error|fatal|exception)\s*:/i,
  /\blevel["']?\s*[=:]\s*["']?(?:error|fatal|critical)\b/i,
];

export function isErrorLine(line: string): boolean {
  const head = line.slice(0, LOOKED_AT);
  if (!HINT.test(head)) return false;
  const said = head.replace(ZERO, " ");
  return MARKS.some((mark) => mark.test(said));
}
