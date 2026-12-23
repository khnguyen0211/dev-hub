"""Two registers that keep a known gap from being forgotten.

- `docs/reviews.md`: which commits somebody other than the author tried to break. `unreviewed` lists the commits no row
  covers that touch a risky path (`.claude/harness.json` `risky`).
- `docs/open-points.md`: what is known and not done, or done and not verified. A "Not verified" part of a journal is read by
  nobody again. A newer journal names a point of the register for each item, or says `none`.

The form is checked by check.py. What blocks is only the way to `main` (`scripts/to_main.py`), so a date that passes never
turns an unrelated check red.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from checks.harness_config import FILE, config, git, without_older
from checks.journal_notes import not_verified_items

DUE = re.compile(r"^(release|accepted|(?:owner )?(\d{4}-\d{2}-\d{2}))$")
KINDS = ("change", "design", "whole", "waived")
COVERS = {"whole": r"`[0-9a-f]{7,40}`", "design": r"`plans/[\w-]+`"}
RANGE = r"`([0-9a-f]{7,40})\.\.([0-9a-f]{7,40})`"
NEXT = re.compile(r"^Next number: OP-(\d+)$", re.MULTILINE)


def rows(text: str) -> list[list[str]]:
    """Cells of every table row, without heads and separators."""
    lines = [line.strip() for line in text.splitlines()]
    found = []
    for number, line in enumerate(lines):
        is_head = number + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[number + 1])
        if line.startswith("|") and not is_head and not re.match(r"^\|[\s:|-]+\|$", line):
            found.append([cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip("|"))])
    return found


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


# --- open points: | OP-n | since | what | what happens if it stays | due |

def open_points(root: Path) -> list[list[str]]:
    return rows(_read(root / "docs" / "open-points.md"))


def _due_date(text: str) -> date | None:
    """The day a point starts to block. ValueError for a day that does not exist."""
    found = DUE.match(text)
    return date.fromisoformat(found.group(2)) if found and found.group(2) else None


def check_open_points(root: Path) -> list[str]:
    text = _read(root / "docs" / "open-points.md")
    named = NEXT.search(text)
    if not named:
        return ["docs/open-points.md: needs the line `Next number: OP-<n>`, so that the number of a closed point never comes back"]
    problems, seen, following = [], set(), int(named.group(1))
    for row in open_points(root):
        where = f"docs/open-points.md {row[0]}"
        number = re.fullmatch(r"OP-(\d+)", row[0])
        if not number or len(row) != 5 or not all(row):
            problems.append(f"{where}: needs the 5 columns, all filled, the first one a plain OP-<n>")
            continue
        if row[0] in seen or int(number.group(1)) >= following:
            problems.append(f"{where}: the number is used twice, or is not below `Next number`")
        seen.add(row[0])
        try:
            known = DUE.match(row[4])
            _due_date(row[4])
        except ValueError:
            known = None
        if not known:
            problems.append(f"{where}: due is `release`, `accepted`, a date, or `owner <date to ask again>`, not {row[4]!r}")
    return problems + reused_numbers(root, "HEAD") + check_journals(root, following)


def _numbers(rows_: list[list[str]]) -> set[int]:
    return {int(found.group(1)) for row in rows_ if (found := re.fullmatch(r"OP-(\d+)", row[0]))}


def reused_numbers(root: Path, ref: str) -> list[str]:
    """Points that are new since `ref` and have a number that was already given out then: the closed point with that number is
    still named in journals and reviews, which would now speak of another one. No register at `ref`: nothing to compare."""
    code, before = git(root, "show", f"{ref}:docs/open-points.md")
    named = NEXT.search(before) if code == 0 else None
    now = NEXT.search(_read(root / "docs" / "open-points.md"))
    if not named or not now:
        return []
    given = int(named.group(1))
    problems = [f"docs/open-points.md OP-{n}: the number belonged to a closed point; take `Next number`"
                for n in sorted(_numbers(open_points(root)) - _numbers(rows(before))) if n < given]
    if int(now.group(1)) < given:
        problems.append(f"docs/open-points.md: `Next number` went back from OP-{given} to OP-{now.group(1)}")
    return problems


def check_journals(root: Path, following: int) -> list[str]:
    start = config(root)["open_points_from_journal"]
    problems = []
    for entry in sorted((root / "docs" / "journal").glob("*.md")):
        for item in not_verified_items(_read(entry)) if re.match(r"\d{4}-\d\d-\d\d", entry.name) and entry.name >= start else []:
            numbers = [int(n) for n in re.findall(r"\bOP-(\d+)\b", item)]
            nothing = item.strip(" .*_`").lower() in ("none", "nothing")
            if not nothing and (not numbers or max(numbers) >= following):
                problems.append(f"docs/journal/{entry.name}: \"Not verified: {item[:70]}\" names no point of docs/open-points.md; "
                                "what only a journal says is forgotten. Name its OP-n, or write `none`")
    return without_older(root, problems)


def due_now(root: Path, today: date) -> list[str]:
    return [f"{r[0]} ({r[4]}): {r[2]}" for r in open_points(root) if len(r) == 5  # check_open_points names the others
            and (r[4] == "release" or ((day := _due_date(r[4])) is not None and day <= today))]


def for_the_owner(root: Path) -> list[str]:
    return [f"{r[0]} (ask again {r[4][6:]}): {r[2]}" for r in open_points(root)
            if len(r) == 5 and r[4].startswith("owner ")]


# --- reviews: | date | what it covers | kind | by | what it found |

def reviews(root: Path) -> list[list[str]]:
    return rows(_read(root / "docs" / "reviews.md"))


def check_reviews(root: Path) -> list[str]:
    problems = []
    for row in reviews(root):
        where = f"docs/reviews.md {row[0]}"
        if len(row) != 5 or not all(row) or row[2] not in KINDS:
            problems.append(f"{where}: needs the 5 columns, all filled, the kind one of {', '.join(KINDS)}")
        elif not re.fullmatch(COVERS.get(row[2], RANGE), row[1]):
            problems.append(f"{where}: covers `<commit>` (whole), `plans/<folder>` (design) or `<base>..<last>` (change, waived)")
    return problems


def risky_paths(root: Path) -> list[str]:
    return [p for group in config(root)["risky"].values() for p in group]


def _risky_since(root: Path, start: str) -> set[str]:
    """Every path that was risky at `start` or at any commit after it: moving a folder, or taking a line out of the list, does not
    hide what was changed there before."""
    paths = set(risky_paths(root))
    for commit in [start, *git(root, "log", "--format=%H", f"{start}..HEAD", "--", FILE)[1].splitlines()]:
        code, text = git(root, "show", f"{commit}:{FILE}")
        try:
            groups = json.loads(text).get("risky", {}) if code == 0 else {}
            paths |= {p for group in groups.values() for p in group if isinstance(p, str)}
        except (ValueError, AttributeError, TypeError):
            continue  # a broken version in between; the one of today is checked by check_config
    return paths


def _pathspec(path: str) -> str:
    return f":(glob){path}**" if path.endswith("/") else f":(glob){path}"


def check_risky_paths(root: Path) -> list[str]:
    """A path that matches nothing (renamed, mistyped) is a hole in the gate that looks like a pass."""
    if not risky_paths(root):
        return [".claude/harness.json `risky` is empty: no change would ever need a review"]
    if git(root, "rev-parse", "--git-dir")[0] != 0:
        return ["there is no git repository yet: `git init`, or the gate has nothing to look at"]
    return [f".claude/harness.json `risky`: {path} matches no file" for path in risky_paths(root)
            if not git(root, "ls-files", "--cached", "--others", "--exclude-standard", "--", _pathspec(path))[1]]


def unreviewed(root: Path) -> list[str]:
    """Risky commits after the last `whole` review that no `change` or `waived` row covers."""
    found = [r for r in reviews(root) if len(r) == 5]
    whole = [r[1].strip("`") for r in found if r[2] == "whole"]
    if not whole:
        return ["docs/reviews.md has no `whole` row to start from"]
    if git(root, "merge-base", "--is-ancestor", whole[-1], "HEAD")[0] != 0:
        return [f"docs/reviews.md: {whole[-1]} is not in the history of HEAD (a shallow clone knows no history)"]
    covered: set[str] = set()
    for row in found:
        if row[2] in ("change", "waived") and (ends := re.fullmatch(RANGE, row[1])):
            code, commits = git(root, "rev-list", f"{ends.group(1)}..{ends.group(2)}")
            if code != 0:
                return [f"docs/reviews.md: {row[1]} names a commit that does not exist"]
            covered |= set(commits.splitlines())
    code, log = git(root, "log", "--format=%H %h %s", f"{whole[-1]}..HEAD", "--", *map(_pathspec, sorted(_risky_since(root, whole[-1]))))
    if code != 0:
        return ["git log failed: the review state is unknown"]
    return [line[41:] for line in log.splitlines() if line[:40] not in covered]
