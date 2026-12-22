"""Keys of uploads whose answer never came (plan 009 D5.3). The server stores one record per `client_key`, so a command
repeated after a lost connection must send the key of the first try; a command repeated on purpose, after an answer, must
send a new one.

`pending.json` next to the credentials: `{"<fingerprint>": {"key": "cli-…", "at": <epoch seconds>}}`. It holds hashes and
random keys, no secret. When it cannot be read or written the upload goes on with a new key.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from devhub_cli.credentials import credentials_path

KEEP_SECONDS = 7 * 24 * 3600


def pending_path() -> Path:
    return credentials_path().with_name("pending.json")


def fingerprint(server: str, project: str, meta: dict[str, Any], files: list[Path]) -> str:
    """The same command on the same files; a file written again has another time, so it is another upload."""
    stats = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in files]
    return hashlib.sha256(json.dumps([server, project, meta, stats], sort_keys=True).encode()).hexdigest()


def take(print_of_upload: str) -> str:
    """The key of an earlier try of this upload that got no answer, else a new key, remembered until `done`."""
    entries = _load()
    known = entries.get(print_of_upload)
    if known:
        return str(known["key"])
    key = "cli-" + uuid.uuid4().hex
    _save({**entries, print_of_upload: {"key": key, "at": time.time()}})
    return key


def done(print_of_upload: str) -> None:
    """The server answered (stored or refused): the next command is a new upload."""
    entries = _load()
    if entries.pop(print_of_upload, None) is not None:
        _save(entries)


def _load() -> dict[str, dict[str, Any]]:
    path = pending_path()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        oldest = time.time() - KEEP_SECONDS
        return {k: v for k, v in raw.items() if isinstance(v["key"], str) and float(v["at"]) > oldest}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        _warn(f"{path} is damaged and starts anew")
        return {}


def _save(entries: dict[str, dict[str, Any]]) -> None:
    path = pending_path()
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(entries, handle, indent=1)
        os.replace(temp, path)
    except OSError as exc:
        _warn(f"{path} cannot be written ({exc})")


def _warn(what: str) -> None:
    print(f"warning: {what}; if the connection is lost, repeating the command may store the record twice.", file=sys.stderr)
