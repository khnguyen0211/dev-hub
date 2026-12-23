"""A list that stops at a limit has a way on, and the web follows it.

Plan 009 found lists cut in silence: `list_builds` had a `limit` and nothing to ask for the rest (I15, I16), and the web
never looked at a next page although the server offered one. Tests with three rows cannot see that. Two rules on files
that already exist:

1. an operation of `contracts/` with a `limit` also has an argument that continues (`CONTINUES`);
2. a web call of such an operation gives that argument, in the call itself.

Not seen: an operation that stops at a fixed number and has no `limit` at all; nothing in a contract file tells it from a
whole list. Lens "Growth" of `/attack` asks for it.

An exception is a line in `.claude/harness.json` (`contracts.no_way_on`, `contracts.web_first_page_only`) with its reason.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

CONTINUES = {"cursor", "before", "from", "from_line"}


def load_exceptions(root: Path) -> dict[str, dict[str, str]]:
    path = root / ".claude" / "harness.json"
    return json.loads(path.read_text(encoding="utf-8")).get("contracts", {}) if path.is_file() else {}


def rest_lists(openapi: dict) -> dict[str, set[str]]:
    """Every GET with a `limit`: its path and its query arguments."""
    lists = {}
    for path, operations in openapi["paths"].items():
        names = {p["name"] for p in operations.get("get", {}).get("parameters", []) if p["in"] == "query"}
        if "limit" in names:
            lists[path] = names
    return lists


def tool_lists(tools: list[dict]) -> dict[str, set[str]]:
    found = {}
    for tool in tools:
        names = set((tool.get("inputSchema") or tool.get("input_schema") or {}).get("properties", {}))
        if "limit" in names:
            found[tool["name"]] = names
    return found


def without_a_way_on(lists: dict[str, set[str]], allowed: dict[str, str]) -> list[str]:
    return [f"{name} has a `limit` and no argument that continues ({', '.join(sorted(CONTINUES))}): what comes after the "
            "limit cannot be read. Add one, or give the reason in .claude/harness.json `contracts.no_way_on`"
            for name, names in sorted(lists.items()) if not names & CONTINUES and name not in allowed]


# A string, a template literal or a comment: a bracket inside one closes nothing.
SKIPPED = re.compile(r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|//[^\n]*|/\*.*?\*/""", re.DOTALL)
CALL = re.compile(r"""\.GET(?:<[^()]*>)?\(\s*(["'`])([^"'`]+)\1""")


def calls(text: str) -> list[tuple[str, str]]:
    """Every `.GET("path", …)`: the path and its arguments up to the closing bracket, without comments."""
    found = []
    for match in CALL.finditer(text):
        depth, at, arguments = 1, match.end(), ""
        while depth and at < len(text):
            if skipped := SKIPPED.match(text, at):
                arguments += "" if skipped.group(0).startswith("/") else skipped.group(0)
                at = skipped.end()
                continue
            depth += {"(": 1, ")": -1}.get(text[at], 0)
            arguments += text[at]
            at += 1
        found.append((match.group(2), arguments))
    return found


def web_ignores_the_rest(sources: dict[str, str], lists: dict[str, set[str]], allowed: dict[str, str]) -> list[str]:
    problems = []
    for name, text in sorted(sources.items()):
        for path, arguments in calls(text):
            ways = lists.get(path, set()) & CONTINUES
            if ways and path not in allowed and not any(re.search(rf"\b{way}\b\s*[:,}}]", arguments) for way in ways):
                problems.append(f"{name}: {path} can continue ({', '.join(sorted(ways))}) and this call never asks: rows "
                                "past the first page do not exist for the user. Load them, or say why in "
                                ".claude/harness.json `contracts.web_first_page_only`")
    return problems


def unused(allowed: dict[str, str], known: set[str], key: str) -> list[str]:
    """An exception for something that is gone, or without a reason, is a hole nobody remembers."""
    return [f".claude/harness.json `contracts.{key}`: {name!r} " + ("needs a reason" if name in known else "is not in contracts/")
            for name, reason in allowed.items() if name not in known or not reason.strip()]


def check_contracts(root: Path) -> list[str]:
    openapi = json.loads((root / "contracts" / "openapi.json").read_text(encoding="utf-8"))
    raw = json.loads((root / "contracts" / "mcp-tools.json").read_text(encoding="utf-8"))
    rest, tools = rest_lists(openapi), tool_lists(raw["tools"] if isinstance(raw, dict) else raw)
    exceptions = load_exceptions(root)
    no_way, first_page = exceptions.get("no_way_on", {}), exceptions.get("web_first_page_only", {})
    api = root / "web" / "src" / "api"
    sources = {f"web/src/api/{p.name}": p.read_text(encoding="utf-8") for p in api.glob("use-*.ts")
               if not p.name.endswith(".test.ts")}
    return (without_a_way_on({**rest, **tools}, no_way) + web_ignores_the_rest(sources, rest, first_page)
            + unused(no_way, set(rest) | set(tools), "no_way_on") + unused(first_page, set(rest), "web_first_page_only"))
