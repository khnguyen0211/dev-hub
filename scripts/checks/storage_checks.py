"""Storage boundary checks of scripts/check.py (plan 002, tech design D2).

A remote failure must never reach a request, so every call into a remote object store passes one catch
boundary. Written before the code it governs:
- only `server/app/infra/object_store_s3.py` imports the S3 SDK (`boto3`, `botocore`, `s3transfer`);
- only `server/app/modules/storage/remote_guard.py` calls an `ObjectStore` method (the port declares them,
  the adapter implements them);
- only `server/app/main.py` and `server/app/modules/storage/` use the local blob store
  (`app.infra.blob_storage`), so no upload skips the storage service and its record.
"""

from __future__ import annotations

import ast
from pathlib import Path

SDK_PACKAGES = ("boto3", "botocore", "s3transfer")
SDK_OWNER = "server/app/infra/object_store_s3.py"
# The ObjectStore port (server/app/shared/ports.py); names chosen to be unique in the code base.
REMOTE_METHODS = {"put_object_file", "head_object_info", "get_object_file", "probe_bucket"}
REMOTE_CALLERS = {"server/app/modules/storage/remote_guard.py", SDK_OWNER}
LOCAL_STORE = "app.infra.blob_storage"
LOCAL_STORE_USERS = ("server/app/main.py", "server/app/modules/storage/", "server/app/infra/blob_storage.py")


def _imported(tree: ast.AST) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            found.append((node.module or "", node.lineno))
    return found


def check_storage_file(rel: str, source: str) -> list[str]:
    tree = ast.parse(source, filename=rel)
    problems = []
    for name, line in _imported(tree):
        if name.split(".")[0] in SDK_PACKAGES and rel != SDK_OWNER:
            problems.append(f"{rel}:{line} imports {name}: only {SDK_OWNER} talks to the S3 SDK")
        if (name == LOCAL_STORE or name.startswith(LOCAL_STORE + ".")) and not rel.startswith(LOCAL_STORE_USERS):
            problems.append(f"{rel}:{line} imports {name}: store and read files through the storage service")
    if rel not in REMOTE_CALLERS:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in REMOTE_METHODS:
                problems.append(f"{rel}:{node.lineno} calls {node.func.attr}(): only RemoteGuard calls the remote store")
    return sorted(problems, key=lambda p: int(p.split(":")[1].split(" ")[0]))


def check_storage(root: Path) -> list[str]:
    app = root / "server" / "app"
    if not app.is_dir():
        return []
    problems: list[str] = []
    for path in sorted(app.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        problems += check_storage_file(rel, path.read_text(encoding="utf-8"))
    return problems
