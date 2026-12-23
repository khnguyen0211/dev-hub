"""Takes the harness to another repository, and brings later improvements there (docs/harness.md section 7).

  python scripts/harness_export.py <folder> --name <project> [--set small|full]

Shared files are the same in every project. The export remembers them with their content in `.claude/harness-files.json` of the
other repository, so a second run replaces the ones nobody changed there and only names the others. Starter files
(`scripts/harness_template/*.tmpl`, and the ones below) are written when they are missing and then belong to the project.
It runs no git command and deletes nothing. Python 3.10 or newer, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks.console import use_utf8_console  # noqa: E402

TEMPLATES = "scripts/harness_template"
RECORD = ".claude/harness-files.json"
SMALL = (".claude/skills/attack/SKILL.md", ".claude/agents/reviewer.md")
SHARED = (
    *SMALL,
    *(f".claude/skills/{name}/SKILL.md" for name in ("adr", "checkpoint", "plan", "recover", "resume")),
    *(f".claude/skills/plan/templates/{name}.md" for name in ("requirements", "tasks", "tech-design")),
    *(f".claude/hooks/{name}.py" for name in ("check_on_stop", "guard", "guard_rules", "hooklib", "pre_compact", "session_context")),
    *(f".claude/hooks/tests/test_{name}.py" for name in ("guard_rules", "hooks", "size_check")),
    ".claude/rules/harness.md", ".claude/rules/plans-and-docs.md", ".githooks/pre-push",
    "docs/workflow.md", "docs/harness.md", "docs/context-packet.md",
    "scripts/check.py", "scripts/to_main.py", "scripts/extract_transcript.py", "scripts/checks/__init__.py",
    *(f"scripts/checks/{name}.py" for name in ("console", "harness_checks", "harness_config", "journal_notes", "lanes", "ledger_checks",
                                               "plan_checks")),
    "scripts/checks/tests/__init__.py",
    *(f"scripts/checks/tests/test_{name}.py" for name in ("console", "harness_config", "journal_notes", "lanes", "ledger_checks",
                                                          "plan_checks", "pre_push_hook", "to_main")),
)
# This repository's own file with the rows of its tables taken out: the text above them is the same everywhere.
EMPTIED = ("docs/open-points.md", "docs/reviews.md", "docs/decisions/README.md")
COPIED = (".claude/settings.json",)
SMALL_STARTERS = ("docs/open-points.md", "docs/escapes.md", "docs/conventions.md")


def emptied(text: str) -> str:
    kept, in_body = [], False
    for line in text.splitlines():
        if not line.startswith("|"):
            in_body = False
        elif in_body:
            continue
        elif re.match(r"^\|[\s:|-]+\|$", line):
            in_body = True
        kept.append(line)
    return re.sub(r"^Next number: OP-\d+$", "Next number: OP-1", "\n".join(kept) + "\n", flags=re.MULTILINE)


def starters(name: str) -> dict[str, str]:
    found = {path: emptied(_text(ROOT / path)) for path in EMPTIED} | {path: _text(ROOT / path) for path in COPIED}
    folder = ROOT / TEMPLATES
    for path in sorted(folder.rglob("*.tmpl")):
        text = _text(path).replace("{name}", name).replace("{today}", date.today().isoformat())
        found[path.relative_to(folder).as_posix().removesuffix(".tmpl")] = text
    return found


def _text(path: Path) -> str:
    """Line ends are \n here whatever git made of them, so a file checked out on Windows is still the one that was brought."""
    return path.read_text(encoding="utf-8")


def _mark(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def export(target: Path, name: str, which: str = "full") -> dict[str, list[str]]:
    """Writes the set and returns what happened: new, updated, same, kept (another content was there)."""
    record = target / RECORD
    brought: dict[str, str] = json.loads(_text(record))["shared"] if record.is_file() else {}
    done: dict[str, list[str]] = {"new": [], "updated": [], "same": [], "kept": []}
    for path in SHARED if which == "full" else SMALL:
        text, place = _text(ROOT / path), target / path
        there = _text(place) if place.is_file() else None
        if there is not None and there != text and _mark(there) != brought.get(path):
            done["kept"].append(path)
            continue
        done["new" if there is None else "same" if there == text else "updated"].append(path)
        _write(place, text)
        if path.startswith(".githooks/"):
            place.chmod(0o755)
        brought[path] = _mark(text)
    for path, text in starters(name).items():
        if which == "small" and path not in SMALL_STARTERS:
            continue
        if (target / path).exists():
            done["same" if _text(target / path) == text else "kept"].append(path)
        else:
            _write(target / path, text)
            done["new"].append(path)
    about = "Files of the shared harness and the content they came with. Written by scripts/harness_export.py of the project it comes from."
    _write(record, json.dumps({"about": about, "shared": dict(sorted(brought.items()))}, indent=1) + "\n")
    return done


NEXT = """
Next, in {target}:
  1. git config core.hooksPath .githooks      (the project has its own git hooks already: call .githooks/pre-push from them instead)
     git add --chmod=+x .githooks/pre-push    (a copy made on Windows has no execute bit, and git then skips the hook)
  2. .claude/harness.json: the branches, the code folders and first of all the risky paths
  3. scripts/checks/code_checks.py: the project's own checks. CLAUDE.md: every line with `>`
  4. python scripts/check.py, then commit; the work branch exists: git branch develop
  5. In Claude Code: /attack whole; its first row goes into docs/reviews.md
Files that were kept were there with another content: join them by hand (CLAUDE.md and .claude/settings.json matter most)."""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--name", required=True, help="the name of the other project")
    parser.add_argument("--set", choices=("small", "full"), default="full", dest="which")
    args = parser.parse_args()
    use_utf8_console()
    target = args.folder.resolve()
    if not target.is_dir() or target == ROOT or ROOT in target.parents:
        print(f"{target} must be an existing folder outside this repository")
        return 2
    for what, paths in export(target, args.name, args.which).items():
        if paths:
            print(f"{what} ({len(paths)})" + ("" if what == "same" else ": " + ", ".join(sorted(paths))))
    if args.which == "full":
        print(NEXT.format(target=target))
        if shutil.which("python") is None:
            print("There is no `python` on the PATH here: put the right command into .claude/settings.json, or the guard blocks every call.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
