// The error-line rule of the server (server/app/shared/error_lines.py, ADR 0027), so a line the viewer marks is a line a
// run counts. Both test suites read server/tests/fixtures/error_lines.json.
const LOOKED_AT = 4000;
const HINT = /error|fatal|critical|exception|failed|traceback/i;
const ZERO = /\b(?:0|no|zero|without)\s+(?:errors?|fatals?|exceptions?|failed|failures?)\b|\b(?:errors?|exceptions?|failed|failures?)\s*[:=]\s*0\b(?![.\d])/gi;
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
