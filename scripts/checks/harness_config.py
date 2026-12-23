"""What is special to one project in the reusable harness: `.claude/harness.json`, read here and nowhere else in scripts/.

The hooks read the same file with `hooklib.config`, which never raises: a session must start even when this file is broken.
Here a missing key is an error with its name, because a check that falls back in silence checks nothing.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

FILE = ".claude/harness.json"
LISTS = ("suffixes", "config_suffixes", "folders", "skip_folders", "generated")


def git(root: Path, *args: str) -> tuple[int, str]:
    """(exit code, output). A computer without git answers like a folder without a repository: every caller has to treat both."""
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, ""
    return done.returncode, done.stdout.strip()


def read(path: Path) -> str:
    """A file from before the harness may have another encoding; that is no reason to stop a whole step."""
    return path.read_text(encoding="utf-8", errors="replace")


def config(root: Path) -> dict:
    return json.loads((root / FILE).read_text(encoding="utf-8"))


def branches(root: Path) -> tuple[str, str]:
    """(where work is committed, what is released). The same name twice: a project with one branch."""
    git = config(root)["git"]
    return git["work_branch"], git["release_branch"]


def without_older(root: Path, problems: list[str]) -> list[str]:
    """The rules of form hold for what is written since the harness came. `older_files` names what was there and is left as it is;
    every problem starts with the path it is about."""
    older = config(root).get("older_files", [])
    return [p for p in problems if not any(p.startswith(path) and p[len(path):len(path) + 1] in (":", " ") for path in older)]


def check_config(root: Path) -> list[str]:
    try:
        found = config(root)
    except (OSError, ValueError) as error:
        return [f"{FILE}: {error}"]
    if not isinstance(found, dict):
        return [f"{FILE} is not a JSON object"]
    git, code = found.get("git"), found.get("code")
    wanted = {
        "git.work_branch and git.release_branch (branch names)": isinstance(git, dict)
        and all(isinstance(git.get(k), str) and git[k] for k in ("work_branch", "release_branch")),
        "code.max_lines (a number)": isinstance(code, dict) and type(code.get("max_lines")) is int and code["max_lines"] > 0,
        "lanes (lane: [first words of its step labels])": isinstance(found.get("lanes"), dict)
        and all(_texts(v) and v for v in found["lanes"].values()),
        "risky (group: [paths])": isinstance(found.get("risky"), dict) and all(_texts(v) for v in found["risky"].values()),
        "promises_from_plan (a plan number)": type(found.get("promises_from_plan")) is int,
        "open_points_from_journal (the first characters of a journal name)": isinstance(found.get("open_points_from_journal"), str),
    }
    wanted["older_files (a list of paths from before the harness), or without it"] = _texts(found.get("older_files", []))
    wanted["tests_by_path as {steps: {label: [paths]}, no_slow_step: [paths], runs_everything: [paths], complete_before_release: [{paths, commands}]}, or without it"] = (
        "tests_by_path" not in found or _tests_by_path(found["tests_by_path"]))
    if isinstance(code, dict):
        wanted["code.folders and code.suffixes with at least one entry (else no change would ever be checked)"] = bool(
            code.get("folders") and code.get("suffixes"))
        large = code.get("known_large", {})
        wanted["code.known_large as {path: lines}, or without it"] = isinstance(large, dict) and all(type(n) is int for n in large.values())
    asks = (found.get("guard") or {}).get("ask_commands") if isinstance(found.get("guard"), dict) else None
    wanted["guard.ask_commands (a list of regular expressions, [] for none)"] = isinstance(asks, list) and all(map(_expression, asks))
    wanted |= {f"code.{key} (a list of texts)": isinstance(code, dict) and _texts(code.get(key)) for key in LISTS}
    return [f"{FILE} needs {what}" for what, good in wanted.items() if not good]


def _tests_by_path(value: object) -> bool:
    if not isinstance(value, dict) or not isinstance(value.get("steps"), dict) or not _texts(value.get("no_slow_step")):
        return False
    groups = value.get("complete_before_release", [])
    return all(_texts(paths) and paths for paths in value["steps"].values()) and _texts(value.get("runs_everything", [])) \
        and isinstance(groups, list) and all(isinstance(g, dict) and _texts(g.get("paths")) and _texts(g.get("commands")) for g in groups)


def _expression(value: object) -> bool:
    try:
        return isinstance(value, str) and bool(value) and bool(re.compile(value))
    except re.error:
        return False


def _texts(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value)
