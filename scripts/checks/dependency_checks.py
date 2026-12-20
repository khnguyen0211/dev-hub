"""Dependency and transaction checks of scripts/check.py (plan 003, tech design D2.3, rules A3, A4, A6).

Plan 001 named a repository per module and the code skipped it with no check noticing (ADR 0007). These checks
hold the rules of plan 003's module design the same way, written before the code they govern:

- A3 module edges: a module under `server/app/modules/` imports another module only along an edge listed in
  `ALLOWED_EDGES`; the graph has no cycle; a service never reaches a third module through another service's
  attribute (`self.projects.identity.x`), which hides an edge from the import graph.
- A4 unit of work: a method whose docstring starts "In the caller's transaction" never commits: it calls none of
  `commit`, `write_or_conflict`, `commit_or_conflict` (races go through `insert_or_conflict`, a SAVEPOINT).
- A6 background work: `asyncio.create_task` only in `server/app/infra/jobs.py`, the one supervisor.

Each function returns a list of problems (empty = pass); paths are POSIX, relative to the repository root.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

# A3: the module edges of plan 003, tech design D2.1, and plan 005 D2.3 R6. A new edge is a design change: an ADR or a plan names it first.
ALLOWED_EDGES: dict[str, set[str]] = {
    "activity": set(),
    "users": {"activity"},
    "devices": {"users", "activity"},
    "oauth": {"devices", "users", "projects", "activity"},
    "projects": {"users", "devices", "activity"},
    "invitations": {"projects", "users", "activity"},
    "files": {"projects", "activity"},
    "builds": {"projects", "files", "activity", "records"},
    "runs": {"projects", "builds", "activity", "devices", "users", "records"},
    "records": set(),  # plan 005 D10.3: the files of builds and runs, no tables
    "overview": {"projects", "files", "builds", "runs", "activity"},
    "storage": set(),
    "mail": set(),  # plan 008: callers use ctx.mail and app.shared.ports, never this module (mail_checks.py)
}
# Attribute names under which services are held (`Services` properties and constructor fields).
SERVICE_ATTRIBUTES = set(ALLOWED_EDGES) | {"tokens", "connect", "project_users", "folders", "records_intake",
                                           "records_reader"}
CALLER_TX = "In the caller's transaction"
COMMITTING_CALLS = {"commit", "write_or_conflict", "commit_or_conflict"}
TASK_OWNER = "server/app/infra/jobs.py"


def _module_imports(tree: ast.AST) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                 else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
        for name in names:
            match = re.match(r"^app\.modules\.([a-z_]+)", name)
            if match:
                found.append((match.group(1), node.lineno))
    return found


def module_graph(root: Path) -> tuple[dict[str, set[str]], list[str]]:
    """The import graph between modules and the problems of unlisted edges."""
    modules = root / "server" / "app" / "modules"
    graph: dict[str, set[str]] = {}
    problems: list[str] = []
    if not modules.is_dir():
        return graph, problems
    for path in sorted(modules.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        source_module = rel.split("/")[3]
        if source_module.startswith("_") or rel.count("/") < 4:
            continue
        graph.setdefault(source_module, set())
        for target, line in _module_imports(ast.parse(path.read_text(encoding="utf-8"))):
            if target == source_module:
                continue
            graph[source_module].add(target)
            if target not in ALLOWED_EDGES.get(source_module, set()):
                problems.append(f"{rel}:{line} imports app.modules.{target}: edge {source_module} → {target} "
                                f"is not in the module design (ALLOWED_EDGES, tech design D2.1)")
    return graph, problems


def find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    cycles: list[list[str]] = []
    state: dict[str, int] = {}  # 1 = on the stack, 2 = done

    def visit(node: str, stack: list[str]) -> None:
        state[node] = 1
        for nxt in sorted(graph.get(node, ())):
            if state.get(nxt) == 1:
                cycles.append(stack[stack.index(nxt):] + [nxt])
            elif nxt not in state:
                visit(nxt, stack + [nxt])
        state[node] = 2

    for node in sorted(graph):
        if node not in state:
            visit(node, [node])
    return cycles


def check_attribute_chains(rel: str, source: str) -> list[str]:
    """`self.projects.identity` in a module: the hidden edge of a service reached through another one."""
    problems = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Attribute) and node.attr in SERVICE_ATTRIBUTES
                and isinstance(node.value, ast.Attribute) and node.value.attr in SERVICE_ATTRIBUTES
                and isinstance(node.value.value, ast.Name) and node.value.value.id == "self"):
            problems.append(f"{rel}:{node.lineno} reaches self.{node.value.attr}.{node.attr}: "
                            f"inject the {node.attr} service instead")
    return problems


def check_unit_of_work(rel: str, source: str) -> list[str]:
    problems = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        doc = ast.get_docstring(node) or ""
        if not doc.startswith(CALLER_TX):
            continue
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            name = (call.func.attr if isinstance(call.func, ast.Attribute)
                    else call.func.id if isinstance(call.func, ast.Name) else "")
            on_savepoint = (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)
                            and call.func.value.id == "savepoint")  # releases a SAVEPOINT, not the transaction
            if name in COMMITTING_CALLS and not on_savepoint:
                problems.append(f"{rel}:{call.lineno} {node.name}() runs in the caller's transaction but calls "
                                f"{name}(): leave the commit to the use case (insert_or_conflict for races)")
    return problems


def check_task_creation(rel: str, source: str) -> list[str]:
    if rel == TASK_OWNER:
        return []
    return [f"{rel}:{node.lineno} creates a task: register a step with app.infra.jobs instead"
            for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "create_task"]


def check_dependencies(root: Path) -> list[str]:
    app = root / "server" / "app"
    if not app.is_dir():
        return []
    graph, problems = module_graph(root)
    problems += [f"module cycle: {' → '.join(cycle)}" for cycle in find_cycles(graph)]
    for path in sorted(app.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        if rel.startswith("server/app/modules/"):
            problems += check_attribute_chains(rel, source)
        problems += check_unit_of_work(rel, source)
        problems += check_task_creation(rel, source)
    return problems
