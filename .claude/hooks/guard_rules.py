"""Decision rules of the dev-hub guard: pure functions, tested in tests/test_guard_rules.py.

`check(tool_name, tool_input)` returns None (no objection) or a Decision:
  deny  secrets (.env files, secrets/, keys) and any `git push`
  ask   production access, destructive data commands, git history rewrites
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


def _check_remote(words: list[str], masked_line: str) -> Decision | None:
    head = words[0].lower().rsplit("/", 1)[-1].removesuffix(".exe")
    if head in _REMOTE_TOOLS:
        return Decision("ask", f"`{head}` reaches another machine (production?). Only with the owner's approval.")
    if head == "docker":
        if any(w in ("-H", "--host", "context") or w.startswith("--host=") for w in words[1:]):
            return Decision("ask", "This docker command targets another host or context (production?).")
        if "compose" in words and any("prod" in w.lower() for w in words):
            return Decision("ask", "Production compose file: only with the owner's approval.")
    if "DOCKER_HOST=" in masked_line:
        return Decision("ask", "DOCKER_HOST points docker at another host (production?).")
    return None


_SQL_DESTRUCTIVE = re.compile(r"\b(drop\s+(database|schema|table)|truncate\s+(table\s+)?\w)", re.IGNORECASE)


def _check_destructive(words: list[str], line: str) -> Decision | None:
    lowered = [w.lower() for w in words]
    head = lowered[0].rsplit("/", 1)[-1]
    if head == "docker":
        if "down" in lowered and ("-v" in lowered or "--volumes" in lowered):
            return Decision("ask", "`docker compose down -v` deletes the database volume.")
        if "volume" in lowered and ("rm" in lowered or "prune" in lowered):
            return Decision("ask", "This deletes docker volumes (data).")
        if "system" in lowered and "prune" in lowered:
            return Decision("ask", "docker system prune can delete volumes and images.")
    recursive = any(w in ("-r", "-rf", "-fr", "-R", "-recurse") or w.startswith("-r") for w in lowered[1:])
    if head in ("rm", "remove-item", "rmdir") and recursive and any(re.search(r"(^|[\\/])data([\\/]|$)", w) for w in lowered[1:]):
        return Decision("ask", "This deletes the data/ folder.")
    if _SQL_DESTRUCTIVE.search(line):
        return Decision("ask", "Destructive SQL (DROP/TRUNCATE).")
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


def check_shell(command: str) -> Decision | None:
    masked = mask_quotes(command)
    if _mentions_secret(command, masked):
        return Decision("deny", "The command touches a secret file (.env, secrets/, keys). Use .env.example; "
                                "ask the owner for any value you need.")
    asks: list[Decision] = []
    for words in segments(command):
        for rule in (_check_git(words), _check_remote(words, masked), _check_destructive(words, command)):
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
