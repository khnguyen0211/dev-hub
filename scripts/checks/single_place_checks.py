"""One place per decision (plan 005, tech design D2.3): checks that keep each decision where the design put it.

- R3 content kind: the byte signatures that classify content (NUL, zip, gzip, 7z, rar, BOMs) and `codecs.BOM_*`
  appear in `server/app` only in `shared/content_kind.py`.
- R5 pure rules: the rule files import nothing from `app.infra`, `app.api`, `app.mcp`, a `service` or a
  `repository`, and no SQLAlchemy.
- R8 names: `.casefold()` appears in `server/app` only in `shared/names.py`.
- R10 one tree: `role="tree"` appears in `web/src` only in `components/ui/Tree.tsx`.

A rule is enforced once the file that owns its decision exists (`content_kind.py`, `names.py`, `tree-model.ts`),
so the check passes on the code from before plan 005 and governs the new code from its first line. Each function
returns a list of problems (empty = pass); paths are POSIX, relative to the repository root.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

CONTENT_KIND = "server/app/shared/content_kind.py"
NAMES = "server/app/shared/names.py"
TREE = "web/src/components/ui/Tree.tsx"
TREE_MODEL = "web/src/lib/tree-model.ts"
SIGNATURES = (b"\x00", b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08", b"\x1f\x8b", b"7z\xbc\xaf\x27\x1c",
              b"Rar!\x1a\x07", b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")
PURE_FILES = ("server/app/modules/files/push_rules.py", "server/app/modules/projects/structure.py",
              "server/app/modules/records/domain.py", "server/app/modules/invitations/mail_content.py",
              CONTENT_KIND, NAMES)
IMPURE_PREFIXES = ("app.infra", "app.api", "app.mcp", "sqlalchemy")
IMPURE_LAST = {"service", "repository", "models"}
TREE_ROLE = re.compile(r"""role\s*=\s*(\{\s*)?["']tree["']""")


def check_content_kind(rel: str, source: str) -> list[str]:
    """R3: no sniffing outside content_kind.py."""
    if rel == CONTENT_KIND:
        return []
    problems = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, bytes) and node.value:
            if any(node.value.startswith(sig) for sig in SIGNATURES):
                problems.append(f"{rel}:{node.lineno} classifies content with {node.value[:8]!r}: "
                                f"use app.shared.content_kind.sniff (one place, R3)")
        elif (isinstance(node, ast.Attribute) and node.attr.startswith("BOM")
              and isinstance(node.value, ast.Name) and node.value.id == "codecs"):
            problems.append(f"{rel}:{node.lineno} reads codecs.{node.attr}: "
                            f"use app.shared.content_kind (one place, R3)")
    return problems


def check_pure(rel: str, source: str) -> list[str]:
    """R5: a rule file has no I/O and no adapter, service or repository import."""
    problems = []
    for node in ast.walk(ast.parse(source)):
        names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                 else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
        for name in names:
            if name.startswith(IMPURE_PREFIXES) or name.rsplit(".", 1)[-1] in IMPURE_LAST:
                problems.append(f"{rel}:{node.lineno} imports {name}: rule files are pure (R5); "
                                f"pass what they need in as values")
    return problems


def check_casefold(rel: str, source: str) -> list[str]:
    """R8: names are compared only through app.shared.names.name_key."""
    if rel == NAMES:
        return []
    return [f"{rel}:{node.lineno} calls .casefold(): compare names with app.shared.names.name_key (R8)"
            for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "casefold"]


def check_tree_role(rel: str, source: str) -> list[str]:
    """R10: one tree component; pages feed it through lib/tree-model.ts."""
    if rel == TREE:
        return []
    return [f"{rel}:{number} renders role=\"tree\": use components/ui/Tree.tsx with a lib/tree-model.ts adapter "
            f"(R10)" for number, line in enumerate(source.splitlines(), start=1) if TREE_ROLE.search(line)]


def check_single_places(root: Path) -> list[str]:
    problems: list[str] = []
    app = root / "server" / "app"
    enforce_kind = (root / CONTENT_KIND).is_file()
    enforce_names = (root / NAMES).is_file()
    if app.is_dir():
        for path in sorted(app.rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            source = path.read_text(encoding="utf-8")
            if enforce_kind:
                problems += check_content_kind(rel, source)
            if enforce_names:
                problems += check_casefold(rel, source)
            if rel in PURE_FILES:
                problems += check_pure(rel, source)
    web = root / "web" / "src"
    if (root / TREE_MODEL).is_file() and web.is_dir():
        for path in sorted(web.rglob("*.tsx")):
            rel = path.relative_to(root).as_posix()
            problems += check_tree_role(rel, path.read_text(encoding="utf-8"))
    return problems
