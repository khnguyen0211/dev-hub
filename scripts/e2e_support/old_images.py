"""Removes the images of older versions that a test stack left behind (ADR 0034).

Every version has its own tag (`devhub-server:0.4.0`), and `docker compose down` keeps images. On the VPS `update.sh` removes the
old tags; here the end of `e2e.py` and `upgrade_rehearsal.py` does. The build cache is not touched: it belongs to every project
of this computer, and Docker limits it (`builder.gc` in its settings, `deploy/CLAUDE.md`).
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path

NAMES = ("devhub-server", "devhub-proxy")


def old_images(compose_text: str, listed: Iterable[str]) -> list[str]:
    """Our images whose tag is not the one of compose.yaml; none when compose.yaml names no tag. `previous` is the VPS's way back."""
    current = set(re.findall(rf"^\s*image: ((?:{'|'.join(NAMES)}):\S+)", compose_text, re.MULTILINE))
    if len(current) != len(NAMES):
        return []
    ours = {ref.strip() for ref in listed if ref.strip().split(":")[0] in NAMES}
    return sorted(ref for ref in ours - current if not ref.endswith((":previous", ":<none>")))


def _docker(*args: str) -> str:
    return subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def remove_old_images(root: Path, docker: Callable[..., str] = _docker) -> None:
    """Never fails a run: Docker itself refuses an image that a container uses, and that image stays."""
    filters = [word for name in NAMES for word in ("--filter", f"reference={name}")]
    listed = docker("images", "--format", "{{.Repository}}:{{.Tag}}", *filters).splitlines()
    for ref in old_images((root / "compose.yaml").read_text(encoding="utf-8"), listed):
        docker("image", "rm", ref)
