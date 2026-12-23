"""Files that a program on this PC obeys by itself (ADR 0031): an agent, an editor, the shell or git reads them because of
their name and place, and does what they say. Any member of a project can push one, so a pull leaves them out and names
them; the user takes one with `--allow-tool-file`. Files of git and of this CLI are never taken.
"""

from __future__ import annotations

import re
import subprocess
import unicodedata
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Any

from devhub_cli.config import CliError
from devhub_cli.names import name_key
from devhub_cli.safe_paths import safe_target

# Written as `_plain` returns a name. A folder counts with all that is below it, at any depth of the project.
NEVER = {".git", ".dev-hub", ".dev-hub.json"}
# Any folder that holds HEAD, config, objects/ and refs/ is a repository for git, whose config can name a command that
# `git status` runs. Without this one file it is none.
HEAD_OF_GIT = "head"
# What git reads or runs in a folder that is a repository already, because a HEAD is on the disk.
IN_A_REPOSITORY = {"commondir", "config", "config.worktree", "gitdir", "hooks", "info", "modules", "objects", "packed-refs",
                   "refs", "reftable", "worktrees"}
OBEYED_FOLDERS = {
    ".agents", ".amazonq", ".augment", ".claude", ".claude-plugin", ".clinerules", ".codex", ".continue", ".cursor",
    ".devcontainer", ".factory", ".fleet", ".gemini", ".githooks", ".github", ".husky", ".idea", ".junie", ".kiro", ".opencode",
    ".qwen", ".roo", ".trae", ".vs", ".vscode", ".windsurf", ".zed",
}
OBEYED_NAMES = {
    ".aider.conf.yml", ".bash_login", ".bash_profile", ".bashrc", ".cursorrules", ".devcontainer.json", ".envrc", ".exrc",
    ".gitconfig", ".goosehints",
    ".mcp.json", ".nvim.lua", ".nvimrc", ".pre-commit-config.yaml", ".profile", ".rules", ".windsurfrules",
    ".zlogin", ".zprofile", ".zshenv", ".zshrc", "agent.md", "agents.md", "agents.override.md", "claude.local.md", "claude.md", "gemini.md", "opencode.json",
    "opencode.jsonc", "qwen.md",
}
OBEYED_PATTERN = re.compile(r"\.?lefthook(-local)?\.(ya?ml|toml|jsonc?)|.+\.code-workspace")
SHORT_NAME_OF_GIT = re.compile(r"git~\d+")  # what Windows may call `.git`
SAFE_TO_TYPE = re.compile(r"[\w./-]+")
SHOWN = 50


def _plain(name: str) -> str:
    """The name as a disk may understand it: letter case, trailing dots and invisible characters make no other file."""
    visible = "".join(c for c in name if unicodedata.category(c) != "Cf")
    return name_key(visible).rstrip(". ")


def _names(path: str) -> list[str]:
    return [_plain(part) for part in path.split("/")]


def _is_never(path: str) -> bool:
    names = _names(path)
    return names[-1] == HEAD_OF_GIT or any(name in NEVER or SHORT_NAME_OF_GIT.fullmatch(name) for name in names)


def _is_obeyed(path: str) -> bool:
    names = _names(path)
    return (names[-1] in OBEYED_NAMES or OBEYED_PATTERN.fullmatch(names[-1]) is not None
            or any(name in OBEYED_FOLDERS for name in names))


def never_pulled(path: str) -> bool:
    """Whether a pull never writes this name, also when the user names it."""
    return _is_never(path)


def _in_a_repository(root: Path, path: Path) -> bool:
    """Whether `path` is a part of git's own files in a folder that holds a HEAD on the disk (a bare repository)."""
    names = path.relative_to(root).parts
    return any(_plain(name) in IN_A_REPOSITORY and root.joinpath(*names[:n], "HEAD").is_file() for n, name in enumerate(names))


def _hooks_folders(root: Path) -> list[Path]:
    """The folder that `core.hooksPath` of the repository around `root` names, if any: git runs what lies there. A relative
    answer of git counts from `root` (seen with git 2.50); the top of the repository is taken as well."""
    try:
        said = subprocess.run(["git", "rev-parse", "--show-toplevel", "--git-path", "hooks"], cwd=root, capture_output=True,
                              text=True, encoding="utf-8", timeout=10, check=True).stdout.splitlines()
        return [Path(start, said[1]).resolve() for start in (root, said[0])]
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError, IndexError):
        return []  # no git or no repository: nothing runs hooks here


def is_tool_file(path: str) -> bool:
    """Whether a pull leaves this name out unless the user names it."""
    return _is_never(path) or _is_obeyed(path)


class NotOneName(CliError):
    """`--allow-tool-file` with something that means every file; exit 2, before any request."""

    FIX = "Name one file or folder from the list of files left out, such as --allow-tool-file CLAUDE.md."

    def __init__(self) -> None:
        super().__init__("--allow-tool-file takes the name of one file or folder, not of everything.", 2)

    def lines(self) -> list[str]:
        return [str(self), f"fix:   {self.FIX}"]

    def data(self) -> dict[str, Any]:
        return {"code": "invalid_input", "cause": str(self), "fix": self.FIX, "problems": []}


class ToolFiles:
    """What one pull leaves out. `allowed`: the files and folders the user named, as the server spells their paths."""

    def __init__(self, allowed: Collection[str] = ()) -> None:
        self.left_out: list[str] = []
        self._hooks: dict[Path, list[Path]] = {}  # per target folder, asked once
        self._allowed = [name_key(name.replace("\\", "/").removeprefix("./").strip("/")) for name in allowed]
        if any(name in ("", ".") for name in self._allowed):
            raise NotOneName

    def leaves_out(self, root: Path, path: str, single: bool = False) -> bool:
        """Whether `path` stays off the disk; it is then in `left_out`. The disk is asked as well: on Windows a folder that
        is here already has a second, short name."""
        base = root.resolve()
        target = safe_target(root, path, single).resolve()
        spellings = {path, target.relative_to(base).as_posix()}
        key = name_key(path)
        named = any(key == name or key.startswith(name + "/") for name in self._allowed)
        never = any(map(_is_never, spellings)) or _in_a_repository(base, target)
        if never or (not named and (any(map(_is_obeyed, spellings)) or self._is_hook(base, target))):
            self.left_out.append(path)
            return True
        return False

    def _is_hook(self, base: Path, target: Path) -> bool:
        if base not in self._hooks:
            self._hooks[base] = _hooks_folders(base)
        return any(target.is_relative_to(folder) for folder in self._hooks[base])

    def lines(self) -> list[str]:
        """The lines of the text answer."""
        lines = [f"  left out   {path} ({_why(path)})" for path in self.left_out[:SHOWN]]
        if len(self.left_out) > SHOWN:
            lines.append(f"  … and {len(self.left_out) - SHOWN} more left out (all of them: --json)")
        return lines


def _why(path: str) -> str:
    if _is_never(path) or not _is_obeyed(path):  # the second: only the disk knows it, under another name
        return "a file of git or of this CLI, or another name of a tool's file; never written by a pull"
    option = f"--allow-tool-file {path}" if SAFE_TO_TYPE.fullmatch(path) else "--allow-tool-file and its name"
    return f"an agent, an editor or the shell obeys it by itself; only when the user has read and wants it: {option}"


def split(tools: ToolFiles, root: Path, names: Iterable[str]) -> list[str]:
    """The file names of a build or a run that are written into `root`."""
    return [name for name in names if not tools.leaves_out(root, name, single=True)]
