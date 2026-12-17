"""The user's sign-in on this computer: one JSON file in their configuration folder, never in a project.

`%APPDATA%\\dev-hub\\credentials.json` on Windows (readable by that user only, by the folder's permissions),
`$XDG_CONFIG_HOME/dev-hub/credentials.json` elsewhere (mode 0600). Writes are atomic, so a reader sees the old or the
new file; the lock file beside it makes sure one command at a time renews the tokens.
"""

from __future__ import annotations

import json
import os
import secrets
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

from devhub_cli.config import CliError

LOCK_STALE_SECONDS = 30
LOCK_WAIT_SECONDS = 40
LOCK_POLL_SECONDS = 0.1


@dataclass(frozen=True)
class Credentials:
    server: str
    client_id: str
    redirect_port: int
    device: str
    access_token: str = field(repr=False)
    access_expires_at: float
    refresh_token: str = field(repr=False)


def credentials_path() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "dev-hub" / "credentials.json"


def load() -> Credentials | None:
    """The stored sign-in, None when there is none; a damaged file is an error that says what to do."""
    path = credentials_path()
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        data = json.loads(raw)
        return Credentials(
            server=_text(data, "server"), client_id=_text(data, "client_id"), redirect_port=int(data["redirect_port"]),
            device=_text(data, "device"), access_token=_text(data, "access_token"),
            access_expires_at=float(data["access_expires_at"]), refresh_token=_text(data, "refresh_token"))
    except (ValueError, KeyError, TypeError):  # the cause could quote the content: never chained, never printed
        raise CliError(f"{path} is damaged. Delete it and run `devhub login <url>`.") from None


def _text(data: dict[str, object], key: str) -> str:
    value = data[key]
    if not isinstance(value, str) or not value:
        raise ValueError(key)
    return value


def save(credentials: Credentials) -> None:
    path = credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp = path.with_name(f"{path.name}.{os.getpid()}-{secrets.token_hex(4)}.tmp")
    try:
        # Created with its final mode: the tokens are never readable by others, not even for a moment.
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(asdict(credentials), handle, indent=1)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def delete() -> None:
    credentials_path().unlink(missing_ok=True)


@contextmanager
def renewal_lock() -> Iterator[None]:
    """Held while the tokens are renewed. A lock older than 30 s belongs to a command that died: it is taken over."""
    path = credentials_path()
    lock = path.with_name(path.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    mine = secrets.token_hex(8)
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    while not _take(lock, mine):
        if time.monotonic() > deadline:
            raise CliError(f"Another devhub command is renewing the sign-in. If none is running, delete {lock}.")
        _drop_if_stale(lock)
        time.sleep(LOCK_POLL_SECONDS)
    try:
        yield
    finally:
        _release(lock, mine)


def _take(lock: Path, mine: str) -> bool:
    try:
        descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    except PermissionError:
        if os.name == "nt":  # Windows answers this while another process still deletes the lock
            return False
        raise
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(mine)
    return True


def _drop_if_stale(lock: Path) -> None:
    try:
        if time.time() - lock.stat().st_mtime > LOCK_STALE_SECONDS:
            lock.unlink()
    except OSError:
        pass  # released or taken over meanwhile


def _release(lock: Path, mine: str) -> None:
    try:
        if lock.read_text(encoding="utf-8") == mine:  # not a lock another command took over
            lock.unlink()
    except OSError:
        pass  # it goes stale and is taken over
