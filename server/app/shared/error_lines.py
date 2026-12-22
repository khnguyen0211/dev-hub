"""An error line: the one place that decides whether a line of a log reports an error (plan 009 D5.5, ADR 0027).

The web marks lines with the same rule (`web/src/lib/error-line.ts`); both test suites read
`server/tests/fixtures/error_lines.json`, so the two cannot drift apart. The count of a run is taken when it is pushed:
runs stored before a change of this rule keep theirs.
"""

import re

LOOKED_AT = 4000  # characters of a line; a log may hold a line of many megabytes
HINTS = ("error", "fatal", "critical", "exception", "failed", "traceback")  # a cheap test before the expressions
# "0 ERROR found", "ERROR: 0": counted and none. The 0 may also be a channel, a core or a part of a time before the
# level ("Axis 0 ERROR stalled"), so it counts as none only when nothing else follows, or another counter does.
COUNTER = r"(?:warn(?:ing)?s?|pass(?:ed)?|fail(?:ed|ures?)?|errors?|exceptions?|fatals?|criticals?|skipped|info|total)"
NOTHING_MORE = (
    r"\s{0,3}(?:$|[)\]}]|\.\s{0,3}$|[,;|/]\s{0,3}(?:\d|no\b)"
    rf"|[,;|/]?\s{{0,3}}{COUNTER}\s{{0,3}}[:=]\s{{0,3}}\d)"
)
ZERO = re.compile(
    r"\b(?:no|zero|without)\s+(?:errors?|fatals?|exceptions?|failed|failures?)\b"
    rf"|(?<![\w.])0\s+(?:error|fatal|critical|exception|failed)(?:\(s\)|\b)(?=\s{{0,3}}found\b|{NOTHING_MORE})"
    rf"|\b(?:error|fatal|critical|exception|failed)\s*[:=]\s*0\b(?={NOTHING_MORE})",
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
    return any(hint in lowered for hint in HINTS) and MARK.search(ZERO.sub(" ", head)) is not None
