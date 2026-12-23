# 0027. Read ANSI and unmarked UTF-16 files as text, and count error lines by one rule

- Status: Accepted (changes plan 005 D10.5, "bytes that are not UTF-8 are binary")
- Date: 2026-12-23
- Decided by: owner (plan 009 requirements §9.3, approved 2026-12-23); the rules by the agent

## Context
Windows tools write logs in the ANSI code page and in UTF-16 without a byte order mark. One `ü` made a whole log "binary": not readable,
not searchable, no errors counted (plan 009 I7). And the rule for an error line missed `[error]`, `2 tests FAILED` and
`NullReferenceException`, while it counted `0 ERROR found` (I6); server and web each had their own copy.

## Decision
- **Text**: after the detectors that existed, UTF-16 without a mark is recognised by its zero bytes, and bytes without NUL or control
  characters, at most 30 % above 127, are read as Windows-1252, unless most of its multi-byte characters are good UTF-8 (UTF-8 with a
  few bad bytes). The stored blob never changes.
- **Error line**: `server/app/shared/error_lines.py` is the rule; the web has the same in `web/src/lib/error-line.ts`. Both test suites
  read one file of examples, `server/tests/fixtures/error_lines.json`. A new example goes there first.
  "0 ERROR" is none only at the start of a line or of a part of it with nothing or another counter behind, or after a word when a
  counter follows: in `Axis 0 ERROR` the 0 is the axis. When in doubt a line counts: an error too many is seen, a missing one is not.
- Runs stored before keep their count and their kind.

## Consequences
- In another ANSI page (1250, 1251, 1258) some letters look wrong; ASCII, which holds the error words, is right in all of them.
- A rare binary is taken for text (1 of 5,794 Windows files tried); its download is still byte for byte the same.
- `Slot: 0 FAILED in 3 s` is taken for a summary: nothing tells it from `Tests: 0 FAILED in 3 s`.
- The web may mark more error lines in an old run than that run counts.

## Alternatives considered
- Guess the code page with a library: a new dependency, and still a guess.
- Count old runs again: changes numbers people have already quoted (in the backlog).
