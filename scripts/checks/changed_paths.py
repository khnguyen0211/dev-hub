"""Which steps of scripts/check.py a change needs (`--changed`), from `tests_by_path` of `.claude/harness.json`.

Only the slow steps are named there, each with the paths that it reads. In doubt everything runs: a step that is not named, a changed
path that no entry knows, a comparison that git cannot make, a project without the entry. The complete run belongs to the machine that
stands before a release (docs/workflow.md section 4).
"""

from __future__ import annotations

from pathlib import Path

from checks.harness_config import FILE, branches, config, git

KEY = "tests_by_path"


def under(path: str, entries: list[str]) -> bool:
    """An entry is a folder (it ends with `/`) or exactly one file."""
    return any(path.startswith(entry) if entry.endswith("/") else path == entry for entry in entries)


def _base(root: Path) -> str | None:
    """The commit that is released: what is compared with it is not tested as a whole yet."""
    work, release = branches(root)
    # The pushed branch first: what is merged here and not pushed is not released, and nobody has tested it as a whole.
    for ref in [f"refs/remotes/origin/{release}"] + ([f"refs/heads/{release}"] if work != release else []):
        code, commit = git(root, "merge-base", "HEAD", ref)
        if code == 0 and commit:
            return commit
    return None


def changed(root: Path) -> list[str] | None:
    """Every path that differs from what is released: committed, staged, only in the folder or new. None: git cannot say."""
    base = _base(root)
    if base is None:
        return None
    found: set[str] = set()
    # --no-renames: a file that moved also left its old place.
    for command in (("diff", "--name-only", "--no-renames", "-z", base), ("diff", "--cached", "--name-only", "--no-renames", "-z", base),
                    ("ls-files", "--others", "--exclude-standard", "-z")):
        code, output = git(root, *command)
        if code != 0:
            return None
        found.update(path for path in output.split("\0") if path)
    return sorted(found)


def release_needs(root: Path, paths: list[str] | None) -> list[str]:
    """The commands that must be green on this computer before the release, because the change is hard to take back. [] for none."""
    groups = config(root).get(KEY, {}).get("complete_before_release", [])
    wanted = [command for group in groups if paths is None or any(under(path, group["paths"]) for path in paths) for command in group["commands"]]
    return list(dict.fromkeys(wanted))


def everything_because(root: Path, paths: list[str] | None) -> str | None:
    """Why no step may be left out, or None."""
    rules = config(root).get(KEY)
    if rules is None:
        return f"{FILE} has no `{KEY}`"
    if paths is None:
        return "git cannot compare with what is released"
    if deciding := [path for path in paths if under(path, rules.get("runs_everything", []))]:
        return f"{deciding[0]} decides or starts the steps"
    known = [*rules["no_slow_step"], *(entry for entries in rules["steps"].values() for entry in entries)]
    unknown = [path for path in paths if not under(path, known)]
    return f"`{KEY}` does not know {', '.join(unknown[:3])}{' …' if len(unknown) > 3 else ''}" if unknown else None


def left_out(root: Path, labels: list[str], paths: list[str]) -> set[str]:
    """The steps whose paths did not change. A label belongs to every entry whose name it starts with."""
    steps = config(root)[KEY]["steps"]
    out = set()
    for label in labels:
        entries = [entry for name, names in steps.items() if label.startswith(name) for entry in names]
        if entries and not any(under(path, entries) for path in paths):
            out.add(label)
    return out


def check_tests_by_path(root: Path, labels: list[str]) -> list[str]:
    """An entry that names nothing any more is an error: its step would be left out in silence."""
    rules = config(root).get(KEY)
    if rules is None:
        return []
    problems = [f"{FILE}: {KEY}.steps names {name!r}, and no step of check.py starts so" for name in rules["steps"]
                if not any(label.startswith(name) for label in labels)]
    groups = {**rules["steps"], "no_slow_step": rules["no_slow_step"],
              "runs_everything": rules.get("runs_everything", []),
              "complete_before_release": [path for group in rules.get("complete_before_release", []) for path in group["paths"]]}
    return problems + [f"{FILE}: {KEY}, {group}: {path} does not exist" + ("" if path.endswith("/") or not (root / path).is_dir()
                       else " as a file (a folder ends with `/`)")
                       for group, entries in groups.items() for path in entries
                       if not ((root / path).is_dir() if path.endswith("/") else (root / path).is_file())]
