"""Decision rules of the dev-hub guard: pure functions, tested in tests/test_guard_rules.py.

`check(tool_name, tool_input)` returns None (no objection) or a Decision:
  deny  secrets (.env files, secrets/, keys) and any `git push`
  ask   production access (ssh, scp, rsync, docker on another host or context), git history rewrites
Local data commands (DROP/TRUNCATE, `docker compose down -v`, volume removal) pass: the owner decided on
2026-12-17 that local dev and test data is disposable and prompts for it block the work.
The deny rules in settings.json catch the common forms; these rules catch the variants they miss
(for example `git -C . push`, which a `Bash(git push *)` rule does not match).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

FILE_TOOLS = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Glob", "Grep"}
SHELL_TOOLS = {"Bash", "PowerShell"}


@dataclass(frozen=True)
class Decision:
    kind: str  # "deny" | "ask"
    reason: str


# --- secrets -------------------------------------------------------------------------------
_SECRET_NAME = re.compile(r"(^|[\\/])(\.env(\.(?!example\b)[\w.-]+)?|id_rsa\w*|id_ed25519\w*|credentials\.json)$",
                          re.IGNORECASE)
_SECRET_EXT = re.compile(r"\.(pem|key|p12|pfx)$", re.IGNORECASE)
_SECRET_DIR = re.compile(r"(^|[\\/])secrets([\\/]|$)", re.IGNORECASE)
_SECRET_IN_CMD = re.compile(
    r"(^|[\s'\"=\\/(])(\.env(\.(?!example\b)[\w-]+)*|secrets[\\/][^\s'\"]*|[\w.-]+\.(pem|key|p12|pfx)|id_rsa\w*|id_ed25519\w*)"
    r"(?=$|[\s'\";|&)<>])", re.IGNORECASE)


def is_secret_path(path: str) -> bool:
    path = path.strip().strip("\"'")
    return bool(path) and bool(_SECRET_NAME.search(path) or _SECRET_EXT.search(path) or _SECRET_DIR.search(path))


# --- shell parsing ---------------------------------------------------------------------------
_QUOTED = re.compile(r"\"(?:\\.|[^\"\\])*\"|'[^']*'")
_SEPARATORS = re.compile(r"&&|\|\||[;|&\n]")
_GIT = re.compile(r"^(.*[\\/])?git(\.exe)?$", re.IGNORECASE)
_GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}


def mask_quotes(command: str) -> str:
    """Replace quoted strings by a placeholder so separators and words inside them are ignored."""
    return _QUOTED.sub("Q", command)


def segments(command: str) -> list[list[str]]:
    """Simple commands of a shell line, each as a list of words (quotes masked)."""
    out = []
    for part in _SEPARATORS.split(mask_quotes(command)):
        words = [w for w in part.split() if not re.match(r"^\w+=", w)]  # drop VAR=value prefixes
        if words:
            out.append(words)
    return out


def git_subcommand(words: list[str]) -> tuple[str, list[str]] | None:
    """('push', rest) for `git [-C dir] [-c k=v] push ...`, else None."""
    if not words or not _GIT.match(words[0]):
        return None
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in _GIT_OPTS_WITH_VALUE else 1
    return (words[i].lower(), words[i + 1:]) if i < len(words) else None


def _check_git(words: list[str]) -> Decision | None:
    found = git_subcommand(words)
    if not found:
        return None
    sub, rest = found
    if sub == "push":
        return Decision("deny", "git push is not allowed: agents commit, the owner pushes (CLAUDE.md rule 12).")
    if sub == "rebase" or (sub == "reset" and "--hard" in rest) or (sub == "commit" and "--amend" in rest) \
            or (sub == "clean" and any(w.startswith("-") and "f" in w for w in rest)):
        return Decision("ask", "This rewrites git history or deletes work; CLAUDE.md rule 12 forbids it without the owner.")
    return None


_REMOTE_TOOLS = {"ssh", "scp", "sftp", "rsync"}
_DOCKER_TARGET_OPTS = {"-H", "--host", "-c", "--context"}
_DOCKER_OPTS_WITH_VALUE = _DOCKER_TARGET_OPTS | {"--config", "-l", "--log-level", "--tlscacert", "--tlscert", "--tlskey"}


def _docker_targets_elsewhere(args: list[str]) -> bool:
    """`docker -H x …`, `docker --context x …`, `docker context …`: only docker's own options, before the
    subcommand, count (`docker exec db psql -c …` is local)."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] in _DOCKER_TARGET_OPTS or args[i].startswith(("--host=", "--context=")):
            return True
        i += 2 if args[i] in _DOCKER_OPTS_WITH_VALUE else 1
    return i < len(args) and args[i] == "context"


def _check_remote(words: list[str], masked_line: str) -> Decision | None:
    head = words[0].lower().rsplit("/", 1)[-1].removesuffix(".exe")
    if head in _REMOTE_TOOLS:
        return Decision("ask", f"`{head}` reaches another machine (production?). Only with the owner's approval.")
    # The production compose file run on this machine is a local stack (owner, 2026-12-18); production is
    # reached only through another host or context.
    if head == "docker" and _docker_targets_elsewhere(words[1:]):
        return Decision("ask", "This docker command targets another host or context (production?).")
    if "DOCKER_HOST=" in masked_line:
        return Decision("ask", "DOCKER_HOST points docker at another host (production?).")
    return None


def _mentions_secret(command: str, masked: str) -> bool:
    """A secret path outside quotes, or a quoted string that is itself a path (no spaces).

    Quoted prose such as a commit message that mentions ".env" is not a file access.
    """
    if _SECRET_IN_CMD.search(masked):
        return True
    for quoted in _QUOTED.findall(command):
        inner = quoted[1:-1]
        if inner and not re.search(r"\s", inner) and is_secret_path(inner):
            return True
    return False


_HEREDOC_OP = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_]\w*)\2")
_WRITERS = {"cat", "tee"}


def _heredoc_into_file(line: str) -> tuple[str, bool] | None:
    """(delimiter, tabs allowed) when `line` starts a heredoc that `cat` or `tee` writes into a file.

    Anything else (a shell or interpreter reading the body, a pipe after it, `<<<`, `$((1<<2))`, `<<` inside
    quotes) returns None, so its body stays checked: the guard fails closed.
    """
    if "<<<" in line:
        return None
    found = _HEREDOC_OP.search(line)
    if not found:
        return None
    before, after = mask_quotes(line[: found.start()]), mask_quotes(line[found.end() :])
    if "'" in before or '"' in before or "|" in after or "$((" in before:
        return None
    words = re.split(r"[;&|]", before)[-1].split()
    if not words or words[0] not in _WRITERS:
        return None
    rest = " ".join(words[1:]) + " " + after
    writes = ">" in rest if words[0] == "cat" else bool(re.search(r"(^|\s)[^\s>-]", rest))
    return (found.group(3), found.group(1) == "-") if writes else None


def strip_heredoc_bodies(command: str) -> str:
    """Drop the bodies of heredocs that `cat`/`tee` write into a file: that text is content (code, docs).

    The starting line (with its target) and every line after the closing delimiter stay checked. A heredoc
    without its closing line keeps its whole text.
    """
    lines = command.split("\n")
    out: list[str] = []
    index = 0
    while index < len(lines):
        out.append(lines[index])
        start = _heredoc_into_file(lines[index])
        if start:
            delimiter, tabs = start
            for end in range(index + 1, len(lines)):
                candidate = lines[end].rstrip("\r")
                if (candidate.lstrip("\t") if tabs else candidate) == delimiter:
                    out.append(lines[end])
                    index = end
                    break
        index += 1
    return "\n".join(out)


def check_shell(command: str) -> Decision | None:
    command = strip_heredoc_bodies(command)
    masked = mask_quotes(command)
    if _mentions_secret(command, masked):
        return Decision("deny", "The command touches a secret file (.env, secrets/, keys). Use .env.example; "
                                "ask the owner for any value you need.")
    asks: list[Decision] = []
    for words in segments(command):
        for rule in (_check_git(words), _check_remote(words, masked)):
            if rule and rule.kind == "deny":
                return rule
            if rule:
                asks.append(rule)
    return asks[0] if asks else None


def check(tool_name: str, tool_input: dict) -> Decision | None:
    """The guard's decision for one tool call."""
    if tool_name in SHELL_TOOLS:
        return check_shell(str(tool_input.get("command", "")))
    if tool_name in FILE_TOOLS:
        for key in ("file_path", "notebook_path", "path"):
            value = tool_input.get(key)
            if isinstance(value, str) and is_secret_path(value):
                return Decision("deny", f"{value} is a secret file; it is never read or written by an agent.")
    return None
