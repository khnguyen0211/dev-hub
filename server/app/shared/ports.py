"""Ports to the outside world (docs/architecture.md principle 3). Tests use fakes; an implementation (a local
disk, an S3-compatible bucket) is swapped without touching business code."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


@dataclass(frozen=True, slots=True)
class StoredBlob:
    sha256: str
    size: int


@dataclass(frozen=True, slots=True)
class RawFile:
    """A stored file ready to be sent as a download."""

    path: Path
    filename: str
    content_type: str


@dataclass(frozen=True, slots=True)
class ObjectInfo:
    """What a remote object store says about one object."""

    size: int
    sha256: str | None  # from the object metadata the hub wrote; None when absent


class ObjectStoreError(Exception):
    """The only error an ObjectStore raises. `code` is the provider's error code or the exception class name,
    never a URL, a header or a credential; `retryable` says whether trying later can help."""

    def __init__(self, code: str, message: str, retryable: bool) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.retryable = retryable


class ObjectStore(Protocol):
    """A remote bucket (any S3-compatible service). Methods block; only RemoteGuard calls them, in a thread.

    `deadline` is a `time.monotonic()` value: past it the call stops (an unfinished upload is aborted) and
    raises ObjectStoreError("deadline", ..., retryable=True)."""

    kind: str

    def put_object_file(self, key: str, path: Path, sha256: str, size: int, deadline: float) -> None: ...

    def head_object_info(self, key: str) -> ObjectInfo | None: ...

    def get_object_file(self, key: str, target: Path, deadline: float) -> None: ...

    def probe_bucket(self) -> None: ...


# ---- mail (plan 008, ADR 0023) -----------------------------------------------------------------------------------
MailStatus = Literal["sent", "failed", "off"]


@dataclass(frozen=True, slots=True)
class MailMessage:
    """A mail as a use case sees it: no provider detail. The module that sends builds it in its own pure file."""

    to: str
    subject: str
    text: str
    html: str | None = None
    reply_to: str | None = None


class MailSendError(Exception):
    """The only error a MailSender raises. `status` is the HTTP status when there is one; `name` is a short error name
    of the provider (or "network", "timeout"). Neither holds an address, a link or a key: both go to the log."""

    def __init__(self, status: int | None, name: str) -> None:
        super().__init__(f"{status}: {name}")
        self.status = status
        self.name = name


class MailSender(Protocol):
    """One mail provider. `send_message` blocks (MailService calls it in a thread, within `timeout` seconds) and
    returns the provider's message id, or raises MailSendError. A fallback chain is a MailSender that wraps others."""

    kind: str

    def send_message(self, message: MailMessage, timeout: float) -> str: ...
