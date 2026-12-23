"""Keys of uploads whose answer never came (plan 009 D5.3). The server stores one record per `client_key`, so a command
repeated after a lost connection must send the key of the first try; a command repeated on purpose, after an answer, must
send a new one.

One small file per upload, `pending/<fingerprint>` next to the credentials, holding the key: commands that run at the same
time never write the same file. It holds hashes and random keys, no secret. When it cannot be read or written the upload
goes on with a new key.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from devhub_cli.credentials import credentials_path

KEEP_SECONDS = 7 * 24 * 3600
KEY = re.compile(r"cli-[0-9a-f]{32}")


def pending_folder() -> Path:
    return credentials_path().with_name("pending")


def fingerprint(server: str, project: str, meta: dict[str, Any], files: list[Path]) -> str:
    """The same command on the same files; a file written again has another time, so it is another upload."""
    stats = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in files]
    return hashlib.sha256(json.dumps([server, project, meta, stats], sort_keys=True).encode()).hexdigest()


def take(upload: str) -> str:
    """The key of an earlier try of this upload that got no answer, else a new key, remembered until `done`."""
    path = pending_folder() / upload
    _drop_old()
    try:
        known = path.read_text(encoding="utf-8")
        if KEY.fullmatch(known):
            return known
        _warn(f"{path} is damaged and starts anew")
        path.unlink(missing_ok=True)
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as exc:
        _warn(f"{path} cannot be read ({exc})")
        with contextlib.suppress(OSError):
            path.unlink(missing_ok=True)
    return _create(path, "cli-" + uuid.uuid4().hex)


def done(upload: str) -> None:
    """The server answered (stored or refused): the next command is a new upload."""
    try:
        (pending_folder() / upload).unlink(missing_ok=True)
    except OSError as exc:
        print(f"warning: the key of this upload cannot be removed ({exc}): the same command on the same files gives this "
              f"record again. Delete {pending_folder() / upload}.", file=sys.stderr)


def _create(path: Path, key: str) -> str:
    """Remembers `key` and returns it; when the same command, started at the same time, was first, returns its key."""
    temp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(key)
        try:
            os.link(temp, path)  # whole or not at all, and never over an existing file
        except FileExistsError:
            first = path.read_text(encoding="utf-8")
            return first if KEY.fullmatch(first) else key
        except OSError:  # a disk without hard links
            os.replace(temp, path)
    except (OSError, ValueError) as exc:
        _warn(f"{path} cannot be written ({exc})")
    finally:
        with contextlib.suppress(OSError):
            temp.unlink(missing_ok=True)
    return key


def _drop_old() -> None:
    """After a week nobody repeats the command; a server that stored it says so in its list of runs."""
    oldest = time.time() - KEEP_SECONDS
    try:
        for path in pending_folder().iterdir():
            if path.stat().st_mtime < oldest:
                path.unlink(missing_ok=True)
    except OSError:
        pass  # no folder yet, or another command removed a file first


def _warn(what: str) -> None:
    print(f"warning: {what}; if the connection is lost, repeating the command may store the record twice.", file=sys.stderr)
