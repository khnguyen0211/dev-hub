"""An error line: the one place that decides whether a line of a log reports an error (plan 009 D5.5, ADR 0027).

The web marks lines with the same rule (`web/src/lib/error-line.ts`); both test suites read
`server/tests/fixtures/error_lines.json`, so the two cannot drift apart. The count of a run is taken when it is pushed:
runs stored before a change of this rule keep theirs.
"""

import re

LOOKED_AT = 4000  # characters of a line; a log may hold a line of many megabytes
HINTS = ("error", "fatal", "critical", "exception", "failed", "traceback")  # a cheap test before the expressions
# "0 ERROR found", "ERROR: 0": counted and none. The 0 may also be a channel, a core or a part of a time before the
# level ("Axis 0 ERROR", "Axis 0 ERROR, 3 retries"). So it is none only at the start of the line or of a part of it,
# with nothing or another counter behind; after a word only when a counter follows ("done 0 ERROR, 3 WARNING").
COUNTER = (
    r"(?:warn(?:ing)?s?|pass(?:ed)?|fail(?:ed|ures?)?|errors?|exceptions?|fatals?|criticals?"
    r"|skipped|info|total|tests?|cases?)\b"
)
COUNTER_NEXT = rf"\s{{0,3}}[,;|/]\s{{0,3}}(?:\d{{1,9}}|no)\s{{1,3}}{COUNTER}"
NOTHING_MORE = (
    rf"(?:{COUNTER_NEXT}|\s{{0,3}}(?:$|[)\]}}]|\.\s{{0,3}}$|[,;|/]?\s{{0,3}}{COUNTER}\s{{0,3}}[:=]\s{{0,3}}\d))"
)
PART_START = r"(^\s*|[;(\[|]\s{0,3}|(?:[,:/>\]]|\s-)\s{1,3}|\b(?:with|found)\s{1,3})"
LEVEL = r"(?:error|fatal|critical|exception|failed)"
ZERO = re.compile(
    r"\b(?:no|zero|without)\s+(?:errors?|fatals?|exceptions?|failed|failures?)\b"
    rf"|{PART_START}0\s+(?:{LEVEL}(?:\(s\)|\b)(?={NOTHING_MORE})|failed(?=\s{{1,3}}(?:in\s+\d|tests?\b|cases?\b)|\.\s))"
    rf"|(?<![\w.])0\s+{LEVEL}(?:\(s\)|\b)(?=\s{{0,3}}found\b|{COUNTER_NEXT})"
    rf"|\b{LEVEL}\s*[:=]\s*0\b(?={NOTHING_MORE})",
    re.IGNORECASE,
)
MARK = re.compile(
    r"\b(?:ERROR|FATAL|CRITICAL|EXCEPTION|FAILED|Traceback)\b|Exception\b|(?<=[a-z0-9])Error\b"
    r"|(?i:[\[(<|]\s*(?:error|fatal|critical)\s*[\])>|])|(?i:\b(?:error|fatal|exception)\s*:)"
    r"|(?i:\blevel[\"']?\s*[=:]\s*[\"']?(?:error|fatal|critical)\b)"
)


def is_error_line(line: str) -> bool:
    head = line[:LOOKED_AT]
    lowered = head.lower()
    return any(hint in lowered for hint in HINTS) and MARK.search(ZERO.sub(r"\1 ", head)) is not None
