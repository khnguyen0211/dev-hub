"""Architecture checks of scripts/check.py: the layer rules of docs/architecture.md and ADR 0007, by machine.

Words alone did not hold: plan 001's tech design named a repository.py per module, the code grew without
them and no check noticed. Each function returns a list of problems (empty = pass); paths are POSIX,
relative to the repository root.

Server (`server/app/`):
- a module with tables (`models.py`) has `repository.py` and `service.py`;
- only `repository.py` and `models.py` run statements: elsewhere in a module no SQLAlchemy import except
  `sqlalchemy.ext.asyncio` (session types), no `session.add/execute/scalar/...` call, and no ORM row built
  from a `models` class;
- `domain.py` has no SQLAlchemy, infrastructure, service or repository import (no I/O);
- a module never imports another module's `models` or `repository` (it calls that module's service);
- adapters (`api/`, `mcp/`) import no `models`, no `repository` and no SQLAlchemy (except the error mapping in
  `api/errors.py`).
Web (`web/src/`): a count next to a plural noun goes through `countOf` ("1 file", not "1 files").
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

DATA_FILES = {"models.py", "repository.py"}
DATA_MODULES = {"models", "repository"}
ALLOWED_SQLALCHEMY = ("sqlalchemy.ext.asyncio",)
# Statements and row changes; `commit` and `rollback` stay allowed in a service (it owns the transaction).
SESSION_CALLS = {"add", "add_all", "begin", "begin_nested", "connection", "delete", "execute", "flush", "get",
                 "merge", "refresh", "run_sync", "scalar", "scalars", "stream", "stream_scalars"}
ADAPTER_SESSION_CALLS = SESSION_CALLS | {"commit", "rollback"}
SESSION_OWNERS = {"self", "services", "ctx"}  # `self.session`, `services.session`: not `request.session`
ADAPTER_SQLALCHEMY_OK = {"server/app/api/errors.py": ("sqlalchemy.exc",)}
PLURAL_NOUNS = r"(files|runs|builds|errors|lines|users|devices|invitations|projects|members|folders|versions|revisions)"
# `{n} files` in JSX text and `${n} files` in a template literal; not a prop such as `files={items}`.
PLURAL_PATTERN = re.compile(r"(?<![\w$])\$?\{[^{}\n]+\}\s+" + PLURAL_NOUNS + r"\b(?!\s*=)")


def _package(rel: str) -> str:
    """`server/app/modules/runs/service.py` → `app.modules.runs`."""
    return ".".join(rel.removeprefix("server/").removesuffix(".py").split("/")[:-1])


def _imports(tree: ast.AST, rel: str) -> list[tuple[str, str | None, int]]:
    """(full dotted name, local name, line) for every imported module or name; relative imports resolved.

    `from app.modules.runs import models` yields `app.modules.runs.models` bound to `models`, so the package
    form and the module form are checked alike."""
    found: list[tuple[str, str | None, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(a.name, a.asname, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = _package(rel).split(".")
                parts = parts[: len(parts) - (node.level - 1)] if node.level > 1 else parts
                base = ".".join(parts + ([base] if base else []))
            found.append((base, None, node.lineno))
            found += [(f"{base}.{a.name}", a.asname or a.name, node.lineno) for a in node.names]
    return found


def _module_of(import_name: str) -> tuple[str, str] | None:
    """('runs', 'models') for 'app.modules.runs.models' (and for 'app.modules.runs.models.Run')."""
    match = re.match(r"^app\.modules\.([a-z_]+)\.([a-z_]+)", import_name)
    return (match.group(1), match.group(2)) if match else None


def _is_session(node: ast.AST, aliases: set[str]) -> bool:
    if isinstance(node, ast.Name):
        return node.id == "session" or node.id in aliases
    if isinstance(node, ast.Attribute) and node.attr in {"session", "_session"}:
        return isinstance(node.value, ast.Name) and node.value.id in SESSION_OWNERS
    if isinstance(node, ast.Await):
        return _is_session(node.value, aliases)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):  # self.session.connection()
        return _is_session(node.func.value, aliases)
    return False


def _session_aliases(tree: ast.AST) -> set[str]:
    """Names bound to a session: `db = self.session`, `async with self.sessions() as side`."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_session(node.value, names):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                call = item.context_expr
                func = call.func if isinstance(call, ast.Call) else None
                name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
                if name in {"sessions", "session"} and isinstance(item.optional_vars, ast.Name):
                    names.add(item.optional_vars.id)
    return names


def _session_calls(tree: ast.AST, calls: set[str]) -> list[tuple[str, int]]:
    aliases = _session_aliases(tree)
    return [(node.func.attr, node.lineno) for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in calls
            and _is_session(node.func.value, aliases)]


def _row_constructions(tree: ast.AST, model_names: set[str], model_modules: set[str]) -> list[tuple[str, int]]:
    """`Run(...)` for a name imported from a models module, `models.Run(...)` for an imported models module."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id in model_names:
            found.append((node.func.id, node.lineno))
        elif (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
              and node.func.value.id in model_modules):
            found.append((f"{node.func.value.id}.{node.func.attr}", node.lineno))
    return found


def check_module_file(rel: str, source: str) -> list[str]:
    """Problems of one file under server/app/modules/<module>/ (sub-folders included)."""
    parts = rel.split("/")
    module, name = parts[3], parts[-1]
    tree = ast.parse(source)
    problems = []
    model_names: set[str] = set()
    model_modules: set[str] = set()
    for imported, local, line in _imports(tree, rel):
        target = _module_of(imported)
        if target and target[0] != module and target[1] in DATA_MODULES:
            problems.append(f"{rel}:{line} imports app.modules.{target[0]}.{target[1]}: call the {target[0]} service instead")
        if target and target[1] == "models" and local:
            (model_modules if imported.endswith(".models") else model_names).add(local)
        if name in DATA_FILES:
            continue
        if name == "domain.py" and local is None and imported.startswith(("sqlalchemy", "app.infra")):
            problems.append(f"{rel}:{line} imports {imported}: the domain has no I/O")
        elif name == "domain.py" and target and target[1] in {"service", "repository", "models", "reads"}:
            problems.append(f"{rel}:{line} imports app.modules.{target[0]}.{target[1]}: the domain has no I/O")
        elif imported.startswith("sqlalchemy") and not imported.startswith(ALLOWED_SQLALCHEMY) and local is None:
            problems.append(f"{rel}:{line} imports {imported}: statements belong in repository.py")
    if name in DATA_FILES:
        return sorted(set(problems))
    for call, line in _session_calls(tree, SESSION_CALLS):
        problems.append(f"{rel}:{line} calls session.{call}(): move it into repository.py")
    for model, line in _row_constructions(tree, model_names, model_modules):
        problems.append(f"{rel}:{line} builds a {model} row: the repository builds rows")
    return sorted(set(problems))


def check_adapter_file(rel: str, source: str) -> list[str]:
    tree = ast.parse(source)
    problems = []
    for imported, local, line in _imports(tree, rel):
        target = _module_of(imported)
        if target and target[1] in DATA_MODULES:
            problems.append(f"{rel}:{line} imports app.modules.{target[0]}.{target[1]}: an adapter calls a service only")
        if (imported.startswith("sqlalchemy") and local is None
                and not imported.startswith(ADAPTER_SQLALCHEMY_OK.get(rel, ("\0",)))):
            problems.append(f"{rel}:{line} imports {imported}: an adapter runs no statement")
    for call, line in _session_calls(tree, ADAPTER_SESSION_CALLS):
        problems.append(f"{rel}:{line} calls session.{call}(): an adapter calls a service (or Services) only")
    return sorted(set(problems))


def check_server(root: Path) -> list[str]:
    app = root / "server" / "app"
    if not app.is_dir():
        return []
    problems = []
    for module in sorted(p for p in (app / "modules").iterdir() if p.is_dir() and not p.name.startswith("_")):
        files = {p.name for p in module.glob("*.py")}
        if "models.py" in files:
            problems += [f"server/app/modules/{module.name}/ has tables but no {needed}"
                         for needed in ("repository.py", "service.py") if needed not in files]
    for path in sorted(app.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        if rel.startswith("server/app/modules/") and rel.count("/") >= 4:
            problems += check_module_file(rel, source)
        elif rel.startswith(("server/app/api/", "server/app/mcp/")):
            problems += check_adapter_file(rel, source)
    return problems


def check_web_counts(root: Path) -> list[str]:
    src = root / "web" / "src"
    if not src.is_dir():
        return []
    problems = []
    for path in sorted(src.rglob("*.tsx")) + sorted(src.rglob("*.ts")):
        if path.name.endswith((".test.ts", ".test.tsx", ".stories.tsx")) or path.name == "api-types.ts":
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if PLURAL_PATTERN.search(line):
                problems.append(f"{path.relative_to(root).as_posix()}:{number} count before a plural noun: use countOf")
    return problems
