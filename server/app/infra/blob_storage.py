"""Content-addressed blob store on local disk: <data>/blobs/<workspace>/<sha[0:2]>/<sha>.

Bytes are streamed to a temp file while hashed; the temp file is renamed into place, so a reader never sees a
partial blob and an interrupted upload leaves nothing behind but a removed temp file. With a remote store the
disk holds files waiting for the remote and a cache of remote files (plan 002); only the storage module uses it.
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

    def has(self, workspace_id: UUID, sha256: str) -> bool:
        return self.path(workspace_id, sha256).is_file()

    def touch(self, workspace_id: UUID, sha256: str) -> None:
        """Marks a read: the cache drops the least recently read copies first."""
        try:
            os.utime(self.path(workspace_id, sha256))
        except OSError:
            pass

    def last_read(self, workspace_id: UUID, sha256: str) -> float | None:
        try:
            return self.path(workspace_id, sha256).stat().st_mtime
        except OSError:
            return None

    def remove(self, workspace_id: UUID, sha256: str) -> None:
        _remove_quietly(str(self.path(workspace_id, sha256)))

    def temp_path(self, workspace_id: UUID) -> Path:
        """A fresh file name next to the blobs (same disk, so the final rename is atomic)."""
        folder = self.root / str(workspace_id)
        folder.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=folder, prefix=".restore-")
        os.close(fd)
        return Path(name)

    async def put_from_file(self, workspace_id: UUID, sha256: str, source: Path) -> bool:
        return await asyncio.to_thread(self._put_from_file_sync, workspace_id, sha256, source)

    def _put_from_file_sync(self, workspace_id: UUID, sha256: str, source: Path) -> bool:
        digest = hashlib.sha256()
        with source.open("rb") as handle:
            while chunk := handle.read(CHUNK):
                digest.update(chunk)
        if digest.hexdigest() != sha256:
            _remove_quietly(str(source))
            return False
        target = self.path(workspace_id, sha256)
        target.parent.mkdir(parents=True, exist_ok=True)
        _move_into_place(str(source), target)
        return True

    def sweep_temp_files(self) -> int:
        """Removes `.upload-*` and `.restore-*` files a killed process left behind (at start, before any upload)."""
        removed = 0
        if not self.root.is_dir():
            return 0
        for leftover in [*self.root.glob("*/.upload-*"), *self.root.glob("*/.restore-*")]:
            _remove_quietly(str(leftover))
            removed += 1
        return removed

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
                        raise TooLarge(
                            f"The file is larger than the limit of {max_bytes} bytes.",
                            fix="Send a smaller file, or split or zip it below the limit.",
                            details={"limit": max_bytes},
                        )
                    digest.update(chunk)
                    out.write(chunk)
            sha = digest.hexdigest()
            target = self.path(workspace_id, sha)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                os.remove(temp_name)
            else:
                _move_into_place(temp_name, target)
            return StoredBlob(sha256=sha, size=size)
        except TooLarge:
            _remove_quietly(temp_name)
            raise
        except OSError as exc:
            _remove_quietly(temp_name)
            raise StorageFailed(
                "The server could not write the file to its disk; nothing was stored.",
                fix="Retry later; if it fails again, tell the admin (the server disk may be full).",
            ) from exc


def _move_into_place(temp_name: str, target: Path) -> None:
    """Rename into the content address. A blob that raced in meanwhile has the same bytes (its name is their
    sha256); on Windows renaming onto it fails while a reader holds it open, and the write is then done."""
    try:
        os.replace(temp_name, target)
    except PermissionError:
        if not target.is_file():
            raise
        _remove_quietly(temp_name)


def _remove_quietly(name: str) -> None:
    try:
        os.remove(name)
    except OSError:
        pass
