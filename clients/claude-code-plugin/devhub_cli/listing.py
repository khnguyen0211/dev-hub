"""Which local files a push or init may send.

Inside a git work tree the list comes from git (`ls-files --cached --others --exclude-standard`), so
`.gitignore` is respected exactly as git does. Outside git the folder is walked, skipping well-known build and
tool folders. Either way a secret deny list drops files that must never leave this machine (keys, `.env`,
credentials), and the CLI's own `.dev-hub*` files are never sent.
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from devhub_cli.names import name_key

# Matched against the file name and against the whole relative path (lowercased).
SECRET_PATTERNS = (
    ".env", ".env.*", "*.env", ".envrc", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore",
    "id_rsa*", "id_ed25519*", "id_ecdsa*", "*.ppk", ".netrc", ".npmrc", ".pypirc", ".git-credentials",
    "credentials*", "*credentials.json", "*secret*", "*.tfstate", "*.tfstate.*", "*.kdbx",
    "secrets/*", "*/secrets/*", ".ssh/*", "*/.ssh/*", ".aws/*", "*/.aws/*",
)
SECRET_FOLDERS = {"secrets", ".ssh", ".aws"}  # as in the patterns, for a path whose upper folders are not looked at
ALLOWED_EXAMPLES = (".env.example", ".env.sample", ".env.template")
SKIPPED_DIRS = {".git", ".dev-hub", "node_modules", "__pycache__", ".venv", "venv", ".idea", ".vs", ".mypy_cache",
                ".pytest_cache", ".ruff_cache", "dist", "build", "bin", "obj", "out", ".next", "target"}
OWN_FILES = {".dev-hub.json"}


@dataclass(frozen=True)
class LocalFile:
    path: str  # relative, '/' separated
    absolute: Path
    size: int
    sha256: str


@dataclass
class Listing:
    files: list[LocalFile]
    secrets: list[str]  # relative paths dropped by the deny list


def is_secret(relative: str) -> bool:
    lowered = relative.lower()
    name = PurePosixPath(lowered).name
    if name in ALLOWED_EXAMPLES:
        return False
    return any(fnmatch.fnmatchcase(name, p) or fnmatch.fnmatchcase(lowered, p) for p in SECRET_PATTERNS)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _git_list(root: Path) -> list[str] | None:
    try:
        inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True,
                                text=True, timeout=30)
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return None
        done = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
                              cwd=root, capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    # Paths are relative to `root` because git ran there with pathspec "." .
    return [p for p in done.stdout.decode("utf-8", "replace").split("\0") if p]


def _walk(root: Path) -> list[str]:
    found: list[str] = []
    stack = [root]
    while stack:
        folder = stack.pop()
        for entry in sorted(folder.iterdir()):
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name not in SKIPPED_DIRS:
                    stack.append(entry)
            elif entry.is_file():
                found.append(entry.relative_to(root).as_posix())
    return found


def list_files(root: Path, within: list[str] | None = None) -> Listing:
    """Files under `root` (optionally only below the relative folders or files in `within`)."""
    relative = _git_list(root)
    if relative is None:
        relative = _walk(root)
    prefixes = [w.strip("/") for w in within or [] if w.strip("/") not in ("", ".")]
    files: list[LocalFile] = []
    secrets: list[str] = []
    for rel in sorted(set(relative)):
        parts = PurePosixPath(rel).parts
        if rel in OWN_FILES or any(p in (".git", ".dev-hub") for p in parts):
            continue
        if prefixes and not any(_within(root, parts, p) for p in prefixes):
            continue
        absolute = root / rel
        if not absolute.is_file() or absolute.is_symlink():
            continue  # deleted in the work tree but still in the git index, or a link
        if is_secret(rel):
            secrets.append(rel)
            continue
        files.append(LocalFile(rel, absolute, absolute.stat().st_size, sha256_of(absolute)))
    return Listing(files=files, secrets=secrets)


def _within(root: Path, parts: tuple[str, ...], prefix: str) -> bool:
    """Whether a file is `prefix` or below it; where git and the disk spell one folder in two ways (Windows) both count."""
    head = "/".join(parts[:prefix.count("/") + 1])
    if head == prefix or name_key(head) != name_key(prefix):
        return head == prefix
    try:
        return os.path.samefile(root / head, root / prefix)
    except OSError:
        return False


def folders_of(paths: list[str]) -> list[str]:
    """Every parent folder of the given file paths (not the root), parents before children."""
    folders: set[str] = set()
    for path in paths:
        parent = PurePosixPath(path).parent
        while str(parent) not in (".", ""):
            folders.add(parent.as_posix())
            parent = parent.parent
    return sorted(folders, key=lambda f: (f.count("/"), f))
