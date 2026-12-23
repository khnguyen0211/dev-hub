"""The files of a build or a run, checked before any request (plan 005 D4.4, ADR 0015): files only, every path
present, no name of a file with secrets, no two names that differ only in letter case. Every problem is listed at
once and nothing is uploaded.
"""

from __future__ import annotations

import os
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devhub_cli.config import CliError
from devhub_cli.listing import SECRET_FOLDERS, is_secret
from devhub_cli.names import name_key

MAX_PROBLEM_LINES = 20


@dataclass(frozen=True)
class CliProblem:
    path: str
    code: str
    cause: str
    fix: str

    def data(self) -> dict[str, str]:
        return {"path": self.path, "code": self.code, "message": self.cause, "fix": self.fix}


FIX = "Fix each path as its line says, then run the command again."


class RecordFilesRefused(CliError):
    """The files given to publish-build or push-run have problems; exit 2, nothing sent."""

    def __init__(self, record: str, total: int, problems: list[CliProblem]) -> None:
        paths = len({p.path for p in problems})
        verb = "has" if paths == 1 else "have"
        super().__init__(f"{paths} of the {total} path(s) given for this {record} {verb} a problem; nothing was sent.", 2)
        self.problems = problems

    def lines(self) -> list[str]:
        lines = [str(self), f"fix:   {FIX}"]
        lines += [f"  - {p.path} [{p.code}]: {p.cause} → {p.fix}" for p in self.problems[:MAX_PROBLEM_LINES]]
        if len(self.problems) > MAX_PROBLEM_LINES:
            lines.append(f"  … and {len(self.problems) - MAX_PROBLEM_LINES} more")
        return lines

    def data(self) -> dict[str, Any]:
        return {"code": "invalid_input", "cause": str(self), "fix": FIX, "problems": [p.data() for p in self.problems]}


def zip_command(folder: str, os_name: str) -> str:
    if os_name == "nt":
        return f"Compress-Archive -Path {folder} -DestinationPath {folder}.zip"
    return f"zip -r {folder}.zip {folder}"


def _folder_example(folder: Path, given: str) -> str:
    # Sorted by name key, so every system shows the same two (Windows paths compare without letter case).
    files = (p for p in folder.rglob("*") if p.is_file() and not p.is_symlink())
    inside = sorted(files, key=lambda p: name_key(p.relative_to(folder).as_posix()))[:2]
    base = given.rstrip("/\\")  # Python 3.10: no backslash inside an f-string expression
    shown = [f"{base}/{p.relative_to(folder).as_posix()}" for p in inside]
    return " ".join(shown) or "the files inside it"


def _looks_secret(path: Path, cwd: Path) -> bool:
    """By its name and its folder, as `push` decides (`secrets/prod.txt`). Of a path outside `cwd` only the last folder
    counts: how somebody named a folder far above says nothing about the file. `secrets/` counts two folders up as well,
    also when the command runs inside it."""
    whole = Path(os.path.abspath(path))
    try:
        shown = whole.relative_to(os.path.abspath(cwd)).as_posix()
    except ValueError:
        shown = "/".join(whole.parts[-2:])
    return is_secret(shown) or any(folder.lower() in SECRET_FOLDERS for folder in whole.parts[-3:-1])


def collect_record_files(
    paths: list[str], record: str, cwd: Path, os_name: str = os.name, allowed: Collection[str] = ()
) -> tuple[list[Path], list[CliProblem]]:
    """The files to upload, or the problems of every argument: a folder, a missing path, a name that looks like a file
    with secrets (unless it is in `allowed`), a letter-case clash."""
    files: list[Path] = []
    problems: list[CliProblem] = []
    seen: dict[str, str] = {}
    for given in paths:
        path = Path(given) if Path(given).is_absolute() else cwd / given
        if path.is_dir():
            folder = given.rstrip("/\\") or given
            fix = (f"Pass the files ({_folder_example(path, given)}), or zip the folder "
                   f"({zip_command(folder, os_name)}) and pass the .zip.")
            problems.append(CliProblem(given, "folder_given", f"{given} is a folder; a {record} takes files only.", fix))
            continue
        if not path.is_file():
            problems.append(CliProblem(given, "path_not_found", f"{given} does not exist.",
                                       f"Check the path (it is relative to {cwd})."))
            continue
        if _looks_secret(path, cwd) and path.name not in allowed:
            fix = ("Leave it out. Only when the user says it holds no secret: add "
                   f"--allow-secret-name {path.name}.")
            problems.append(CliProblem(given, "secret_name", f"{path.name} looks like a file with secrets.", fix))
            continue
        other = seen.setdefault(name_key(path.name), path.name)
        if other != path.name or any(f.name == path.name for f in files):
            cause = (f"{path.name} and {other} differ only in letter case; dev-hub treats them as one name."
                     if other != path.name else f"{path.name} is given twice; one {record} holds one file per name.")
            problems.append(CliProblem(given, "name_case_clash", cause, "Rename one of them, or pass only one."))
            continue
        files.append(path)
    return files, problems


def record_files(paths: list[str], record: str, cwd: Path, os_name: str = os.name,
                 allowed: Collection[str] = ()) -> list[Path]:
    """The files to upload; RecordFilesRefused (exit 2) listing every problem when there is one."""
    files, problems = collect_record_files(paths, record, cwd, os_name, allowed)
    if problems:
        raise RecordFilesRefused(record, len(paths), problems)
    return files
