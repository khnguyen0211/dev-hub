"""What `scripts/harness_export.py` finds in a project that has been there for a while, so that nothing of it is an error or started twice.

Only what can be seen goes into the starter files: files from before that do not have the form of the harness, files above the size limit,
files a tool writes, documents about the same thing. It is a snapshot of the first run; the project owns the files after it. What only a
person knows (risky paths, checks) stays open.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from checks import harness_checks, ledger_checks
from checks.harness_config import FILE, git

# A line that says that this file is generated; not one that speaks of other generated things, and not "do not edit" alone.
_AUTO = r"auto(?:matically)?[- ]?generated"
GENERATED = re.compile(rf"\bthis (?:file|code|class) (?:is|was|has been) (?:{_AUTO}\b|generated (?:by|from|with)\b)"
                       rf"|^\W*(?:@generated\b|{_AUTO}(?:\W*$|\W*[>.]|\W+(?:file|code|by|from)\b)|(?:code )?generated (?:by|from|with)\b.*\bdo not edit\b)",
                       re.IGNORECASE)
HEAD_LINES = 12
# What the checks of form look at; one entry of `older_files` is one of these.
HAVE_A_FORM = ("plans/*/", "docs/decisions/*.md", "docs/journal/*.md", ".claude/rules/*.md", ".claude/skills/*/SKILL.md", ".claude/agents/*.md")
# Document of the harness → the name of a document about the same thing, and where the part starts that the shared files need.
SAME_THING = {
    "docs/architecture.md": (r"(?:.*-)?architecture(?:-.*)?", None),
    "docs/conventions.md": (r"(?:.*-)?(?:conventions|(?:code|coding)-(?:standards?|style|guidelines)|style-guide)(?:-.*)?|contributing", "## Tests"),
    "docs/roadmap.md": (r"(?:.*-)?roadmap(?:-.*)?", "Current state"),
    "docs/security.md": (r"(?:.*-)?security(?:-.*)?", "| Threat"),
    "docs/vision.md": (r"(?:(?:project|product|our)-)?vision(?:-statement)?|(?:.*-)?pdr|(?:project|product)-overview(?:-.*)?", None),
}


def point_to_own_documents(target: Path, starters: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """The starter documents; one about something the project already describes only points there. And a line for each of these."""
    fitted, notes = dict(starters), []
    for path, (words, needed_from) in SAME_THING.items():
        if not in_any_case(target, path).exists() and (own := _own_documents(target, words)):
            fitted[path] = _pointer(starters[path], own, needed_from)
            notes.append(f"{path} points to {', '.join(own)}")
    return fitted, notes


def in_any_case(target: Path, path: str) -> Path:
    """`docs/Architecture.md` when that is there: a second file that differs in letter case only cannot be checked out on Windows or a Mac."""
    exact = target / path
    if exact.exists() or not exact.parent.is_dir():
        return exact
    return next((p for p in sorted(exact.parent.iterdir()) if p.name.lower() == exact.name.lower()), exact)


def _own_documents(target: Path, words: str) -> list[str]:
    found = [p for folder in (target, target / "docs") for p in sorted(folder.glob("*.md"))]
    found += [p for p in sorted((target / "docs").glob("*/")) if p.is_dir() and any(p.glob("*.md"))]
    names = [(p.relative_to(target).as_posix() + ("/" if p.is_dir() else ""), _words(p.stem)) for p in found]
    return [path for path, name in names if re.fullmatch(words, name)]


def _words(name: str) -> str:
    """`SystemArchitecture`, `system_architecture`, `System Architecture` → `system-architecture`."""
    return re.sub(r"[\s_-]+", "-", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name)).lower()


def _pointer(starter: str, own: list[str], needed_from: str | None) -> str:
    title = starter.splitlines()[0]
    names = ", ".join(f"`{path}`" for path in own)
    text = f"{title}\n\nThe project's own document is {names}: read it, and write there."
    if needed_from is None:
        return text + "\n"
    return f"{text} Here stands only what the harness needs besides.\n\n{starter[starter.index(needed_from):]}"


def with_a_form(target: Path) -> list[str]:
    """What stands in the places the checks of form look at. Asked before the export writes its own files there."""
    return sorted(p.relative_to(target).as_posix() for pattern in HAVE_A_FORM for p in target.glob(pattern) if p.is_dir() or p.is_file())


def remember_the_past(target: Path, before: list[str], text: str) -> list[str]:
    """Writes `harness.json` (`text`: the starter) with what the checks find in the project today, and returns a line for each kind.
    Runs last: the checks look at the project with the harness in it. They read `harness.json` too; when one of them fails, the unfinished
    file goes away again, so that the next run looks again."""
    place = target / FILE
    place.write_text(text, encoding="utf-8", newline="\n")
    try:
        text, notes = _with_the_past(target, before, text)
    except BaseException:
        place.unlink()
        raise
    place.write_text(text, encoding="utf-8", newline="\n")
    return notes


def _with_the_past(target: Path, before: list[str], text: str) -> tuple[str, list[str]]:
    large = {path: lines for path, (lines, _) in sorted(harness_checks.too_large(target, json.loads(text)["code"]).items())}
    generated = [path for path in large if _is_generated(target / path)]
    known = {path: lines for path, lines in large.items() if path not in generated}
    problems = [*harness_checks.check_rules(target)[0], *harness_checks.check_skills_and_agents(target), *harness_checks.check_plans(target),
                *harness_checks.check_decisions(target), *ledger_checks.check_journals(target, following=1)]
    older = [path for path in before if any(problem.startswith((f"{path}:", f"{path} ")) for problem in problems)]
    notes = []
    for key, value, what in (("generated", generated, "a tool writes them, so they have no size limit"),
                             ("known_large", known, "above the size limit today; they may not grow"),
                             ("older_files", older, "from before, in another form; they are left as they are")):
        text, count = re.subn(rf'^( *)"{key}": (?:\[\]|\{{\}})', lambda m: f'{m[1]}"{key}": {_json(value, m[1])}', text, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"the template of {FILE} needs one empty {key}")
        if value:
            notes.append(f"{FILE} {key}, {what}: {', '.join(value)}")
    return text, notes


def _json(value: object, indent: str) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False).replace("\n", "\n" + indent)


def _is_generated(path: Path) -> bool:
    with path.open(encoding="utf-8", errors="replace") as lines:
        return any(GENERATED.search(line) for _, line in zip(range(HEAD_LINES), lines))


def by_hand(target: Path, written: list[str]) -> list[str]:
    """What only a person can join or decide, found by looking; not a list to read every time."""
    def text(path: str) -> str:
        return (target / path).read_text(encoding="utf-8", errors="replace") if (target / path).is_file() else ""

    notes = []
    if ".claude/hooks/guard.py" not in text(".claude/settings.json"):
        notes.append(".claude/settings.json is the project's own: add the hooks and deny rules of this repository's file, or nothing guards")
    if (target / ".claude" / "CLAUDE.md").is_file():
        notes.append(".claude/CLAUDE.md is there too: join the two in one file")
    for path, form in (("docs/open-points.md", "Next number: OP-"), ("docs/reviews.md", "| Date | Covers | Kind | By | Found |")):
        if form not in text(path):
            notes.append(f"{path} is the project's own: the checks and the gate read this file, so rename yours and run the export again")
    notes += [f"{own.relative_to(target).as_posix()}: rename it to {path}, the harness reads that name and some disks tell letter case apart"
              for path in written if (own := in_any_case(target, path)).name != Path(path).name]
    if "__pycache__" not in text(".gitignore"):
        notes.append(".gitignore: add __pycache__/ and .claude/settings.local.json, or the gate never finds a clean work tree")
    if ignored := git(target, "check-ignore", "--", *written)[1].splitlines():
        notes.append(f".gitignore: git ignores {len(ignored)} files of the harness ({ignored[0]}, …), so no clone has them: take that line out")
    return notes
