// The error-line rule of the server (server/app/shared/error_lines.py, ADR 0027), so a line the viewer marks is a line a
// run counts. Both test suites read server/tests/fixtures/error_lines.json.
const LOOKED_AT = 4000;
const HINT = /error|fatal|critical|exception|failed|traceback/i;
// "0 ERROR found", "ERROR: 0": counted and none. The 0 may also be a channel, a core or a part of a time before the level
// ("Axis 0 ERROR", "Axis 0 ERROR, 3 retries"). So it is none only at the start of the line or of a part of it, with nothing
// or another counter behind; after a word only when a counter follows ("done 0 ERROR, 3 WARNING").
const COUNTER = String.raw`(?:warn(?:ing)?s?|pass(?:ed)?|fail(?:ed|ures?)?|errors?|exceptions?|fatals?|criticals?|skipped|info|total|tests?|cases?)\b`;
const COUNTER_NEXT = String.raw`\s{0,3}[,;|/]\s{0,3}(?:\d{1,9}|no)\s{1,3}${COUNTER}`;
const NOTHING_MORE = String.raw`(?:${COUNTER_NEXT}|\s{0,3}(?:$|[)\]}]|\.\s{0,3}$|[,;|/]?\s{0,3}${COUNTER}\s{0,3}[:=]\s{0,3}\d))`;
const PART_START = String.raw`(^\s*|[;(\[|]\s{0,3}|(?:[,:/>\]]|\s-)\s{1,3}|\b(?:with|found)\s{1,3})`;
const LEVEL = "(?:error|fatal|critical|exception|failed)";
const ZERO = new RegExp(
  String.raw`\b(?:no|zero|without)\s+(?:errors?|fatals?|exceptions?|failed|failures?)\b` +
    String.raw`|${PART_START}0\s+(?:${LEVEL}(?:\(s\)|\b)(?=${NOTHING_MORE})|failed(?=\s{1,3}(?:in\s+\d|tests?\b|cases?\b)|\.\s))` +
    String.raw`|(?<![\w.])0\s+${LEVEL}(?:\(s\)|\b)(?=\s{0,3}found\b|${COUNTER_NEXT})` +
    String.raw`|\b${LEVEL}\s*[:=]\s*0\b(?=${NOTHING_MORE})`,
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
  const said = head.replace(ZERO, "$1 ");
  return MARKS.some((mark) => mark.test(said));
}
