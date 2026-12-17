"""Where server-supplied names may be written, and which server addresses may carry the token.

Paths and names in server answers are data (trust boundary): the server already refuses bad paths, but a
buggy, older or compromised server must still not make the CLI write outside the folder the user chose.
"""

from __future__ import annotations

import ipaddress
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from devhub_cli.config import CliError

# Same segment rules as the server (server/app/modules/projects/domain.py: path_problem).
_BAD_SEGMENT = re.compile(r'[\x00-\x1f<>:"|?*\\]')


def safe_target(root: Path, relative: str, single: bool = False) -> Path:
    """`root / relative` after checking that it cannot leave `root`; `single` allows one name only."""
    parts = relative.split("/")
    problem = (not relative or relative.startswith("/") or (single and len(parts) > 1)
               or any(p in ("", ".", "..") or p != p.strip() or _BAD_SEGMENT.search(p) for p in parts))
    if problem:
        raise CliError(f"The server sent an unsafe path {relative!r}; nothing was written. Tell the owner.")
    base = root.resolve()
    target = base.joinpath(*parts)
    current = base
    for part in parts[:-1]:  # no linked folder on the way may redirect the write
        current = current / part
        if current.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(current)):
            raise CliError(f"{current} is a link; dev-hub does not write through links. Nothing was written.")
    if not target.resolve().is_relative_to(base):
        raise CliError(f"The path {relative!r} leaves {base}; nothing was written. Tell the owner.")
    return target


def plain_http_allowed(url: str) -> bool:
    """http:// sends the token in clear text: allowed only to this machine or the local network."""
    host = (urlsplit(url).hostname or "").lower()
    if host == "localhost" or host.endswith(".local"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback or address.is_private or address.is_link_local
