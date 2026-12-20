"""Mail boundary checks of scripts/check.py (plan 008, tech design D2). Written before the code they govern.

A caller sends mail through `ctx.mail` and imports nothing about a provider, so a provider can change or be chained
without touching a caller (ADR 0023):
- R1 only `server/app/infra/mail_resend.py` imports `urllib.request` or holds the provider's host;
- R2 only the guard (`modules/mail/service.py`) and a later fallback adapter call `.send_message(`;
- R3 only the mail module, `infra/mail_*.py` and the wiring (`main.py`, `services.py`, `cli.py`) import
  `app.modules.mail` or `app.infra.mail_*`.

Each function returns a list of problems (empty = pass); paths are POSIX, relative to the repository root.
"""

from __future__ import annotations

import ast
from pathlib import Path

ADAPTER = "server/app/infra/mail_resend.py"
GUARD = "server/app/modules/mail/service.py"
SENDERS = {GUARD, "server/app/infra/mail_fallback.py"}  # the fallback adapter of a later plan wraps other senders
WIRING = {"server/app/main.py", "server/app/services.py", "server/app/cli.py"}
HOST = "api.resend.com"
MODULE = "app.modules.mail"
ADAPTER_PREFIX = "app.infra.mail_"


def _imports(tree: ast.AST) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            base = node.module or ""
            if base in {"urllib", "app.infra", "app.modules"}:  # `from urllib import request`: the name is the module
                found += [(f"{base}.{a.name}", node.lineno) for a in node.names]
            else:
                found.append((base, node.lineno))
    return found


def _may_import_mail(rel: str) -> bool:
    return rel in WIRING or rel.startswith(("server/app/modules/mail/", "server/app/infra/mail_"))


def check_mail_file(rel: str, source: str) -> list[str]:
    tree = ast.parse(source, filename=rel)
    problems: list[str] = []
    for name, line in _imports(tree):
        if name == "urllib.request" and rel != ADAPTER:
            problems.append(f"{rel}:{line} imports urllib.request: only {ADAPTER} makes the HTTP call to the mail provider (R1)")
        is_mail = name == MODULE or name.startswith((MODULE + ".", ADAPTER_PREFIX))
        if is_mail and not _may_import_mail(rel):
            problems.append(f"{rel}:{line} imports {name}: send mail through ctx.mail and app.shared.ports (R3)")
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and HOST in node.value and rel != ADAPTER:
            problems.append(f"{rel}:{node.lineno} holds the mail provider's host: only {ADAPTER} knows it (R1)")
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "send_message"
                and rel not in SENDERS):
            problems.append(f"{rel}:{node.lineno} calls send_message(): only MailService calls a sender (R2)")
    return sorted(set(problems), key=lambda p: int(p.split(":")[1].split(" ")[0]))


def check_mail(root: Path) -> list[str]:
    app = root / "server" / "app"
    if not app.is_dir():
        return []
    problems: list[str] = []
    for path in sorted(app.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        problems += check_mail_file(rel, path.read_text(encoding="utf-8"))
    return problems
