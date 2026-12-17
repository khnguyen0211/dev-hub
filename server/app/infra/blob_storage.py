"""Content-addressed blob store on local disk: <data>/blobs/<workspace>/<sha[0:2]>/<sha>.

Bytes are streamed to a temp file while hashed; the temp file is renamed into place, so a reader never sees a
partial blob and an interrupted upload leaves nothing behind but a removed temp file.
"""

import asyncio
import hashlib
import os
import tempfile
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from app.shared.errors import StorageFailed, TooLarge
from app.shared.ports import StoredBlob

CHUNK = 1024 * 1024


class LocalBlobStorage:
    def __init__(self, root: Path) -> None:
        self.root = root / "blobs"

    def path(self, workspace_id: UUID, sha256: str) -> Path:
        return self.root / str(workspace_id) / sha256[:2] / sha256

    async def put(self, workspace_id: UUID, source: BinaryIO, max_bytes: int) -> StoredBlob:
        return await asyncio.to_thread(self._put_sync, workspace_id, source, max_bytes)

    async def read_head(self, workspace_id: UUID, sha256: str, max_bytes: int) -> bytes:
        return await asyncio.to_thread(self._read_head_sync, workspace_id, sha256, max_bytes)

    def _read_head_sync(self, workspace_id: UUID, sha256: str, max_bytes: int) -> bytes:
        with self.path(workspace_id, sha256).open("rb") as handle:
            return handle.read(max_bytes)

    def _put_sync(self, workspace_id: UUID, source: BinaryIO, max_bytes: int) -> StoredBlob:
        folder = self.root / str(workspace_id)
        folder.mkdir(parents=True, exist_ok=True)
        digest, size = hashlib.sha256(), 0
        fd, temp_name = tempfile.mkstemp(dir=folder, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as out:
                while chunk := source.read(CHUNK):
                    size += len(chunk)
                    if size > max_bytes:
                        raise TooLarge(f"The file is larger than the limit of {max_bytes} bytes.", {"limit": max_bytes})
                    digest.update(chunk)
                    out.write(chunk)
            sha = digest.hexdigest()
            target = self.path(workspace_id, sha)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                os.remove(temp_name)
            else:
                os.replace(temp_name, target)
            return StoredBlob(sha256=sha, size=size)
        except TooLarge:
            _remove_quietly(temp_name)
            raise
        except OSError as exc:
            _remove_quietly(temp_name)
            raise StorageFailed("The server could not store the file; try again later.") from exc


def _remove_quietly(name: str) -> None:
    try:
        os.remove(name)
    except OSError:
        pass
