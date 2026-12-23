"""Files that a program on this PC obeys by itself (ADR 0031): an agent, an editor, the shell or git reads them because of
their name and place, and does what they say. Any member of a project can push one, so a pull leaves them out and names
them; the user takes one with `--allow-tool-file`. Files of git and of this CLI are never taken.
"""

from __future__ import annotations

import re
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
OBEYED_FOLDERS = {
    ".agents", ".amazonq", ".augment", ".claude", ".claude-plugin", ".clinerules", ".codex", ".continue", ".cursor",
    ".devcontainer", ".factory", ".fleet", ".gemini", ".github", ".husky", ".idea", ".junie", ".kiro", ".opencode",
    ".qwen", ".roo", ".trae", ".vs", ".vscode", ".windsurf", ".zed",
}
OBEYED_NAMES = {
    ".aider.conf.yml", ".bash_profile", ".bashrc", ".cursorrules", ".devcontainer.json", ".envrc", ".exrc", ".goosehints",
    ".mcp.json", ".nvim.lua", ".nvimrc", ".pre-commit-config.yaml", ".profile", ".rules", ".windsurfrules", ".zshenv",
    ".zshrc", "agent.md", "agents.md", "agents.override.md", "claude.local.md", "claude.md", "gemini.md", "opencode.json",
    "opencode.jsonc", "qwen.md",
}
OBEYED_PATTERN = re.compile(r"\.?lefthook(-local)?\.\w+|.+\.code-workspace")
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
        self._allowed = [name_key(name.replace("\\", "/").removeprefix("./").strip("/")) for name in allowed]
        if any(name in ("", ".") for name in self._allowed):
            raise NotOneName

    def leaves_out(self, root: Path, path: str, single: bool = False) -> bool:
        """Whether `path` stays off the disk; it is then in `left_out`. The disk is asked as well: on Windows a folder that
        is here already has a second, short name."""
        on_disk = safe_target(root, path, single).resolve().relative_to(root.resolve()).as_posix()
        spellings = {path, on_disk}
        key = name_key(path)
        named = any(key == name or key.startswith(name + "/") for name in self._allowed)
        if any(map(_is_never, spellings)) or (any(map(_is_obeyed, spellings)) and not named):
            self.left_out.append(path)
            return True
        return False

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
