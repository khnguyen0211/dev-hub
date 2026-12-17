"""Ports to the outside world (docs/architecture.md principle 3). Tests use fakes; an implementation (a local
disk, an S3-compatible bucket) is swapped without touching business code."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol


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
