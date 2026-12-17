"""Ports to the outside world (docs/architecture.md principle 3). Tests use fakes; a later phase can swap
the implementation (for example S3-compatible storage) without touching business code."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Protocol
from uuid import UUID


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


class BlobStorage(Protocol):
    async def put(self, workspace_id: UUID, source: BinaryIO, max_bytes: int) -> StoredBlob:
        """Stream `source` into the store; raise TooLarge past `max_bytes`. Same content is stored once."""
        ...

    def path(self, workspace_id: UUID, sha256: str) -> Path:
        """Local path of a stored blob (FileResponse and line reads use it)."""
        ...

    async def read_head(self, workspace_id: UUID, sha256: str, max_bytes: int) -> bytes:
        """The first `max_bytes` of a blob."""
        ...
