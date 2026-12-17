"""Local blob store: content-addressed writes stay correct when the same content races in (plan 002)."""

import io
import os
import uuid
from pathlib import Path

import pytest

from app.infra import blob_storage
from app.infra.blob_storage import LocalBlobStorage


async def test_same_content_racing_in_is_one_blob_not_an_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """On Windows a rename onto a file another reader holds open fails; the name is the content's sha256, so
    a file already there holds the same bytes and the write is done."""
    store, ws = LocalBlobStorage(tmp_path), uuid.uuid4()
    first = await store.put(ws, io.BytesIO(b"same bytes"), 100)
    real_replace = os.replace

    def busy_target(src: str, dst: str) -> None:
        if Path(dst) == store.path(ws, first.sha256):
            raise PermissionError(13, "the file is in use")
        real_replace(src, dst)

    monkeypatch.setattr(blob_storage.os, "replace", busy_target)
    monkeypatch.setattr(Path, "exists", lambda self: False)  # the other writer finished after our check
    again = await store.put(ws, io.BytesIO(b"same bytes"), 100)
    monkeypatch.undo()
    assert again == first
    assert store.path(ws, first.sha256).read_bytes() == b"same bytes"
    assert not list(store.path(ws, first.sha256).parent.parent.glob(".upload-*"))


async def test_restore_checks_the_sha(tmp_path: Path) -> None:
    store, ws = LocalBlobStorage(tmp_path), uuid.uuid4()
    blob = await store.put(ws, io.BytesIO(b"content"), 100)
    store.remove(ws, blob.sha256)
    wrong = store.temp_path(ws)
    wrong.write_bytes(b"other")
    assert not await store.put_from_file(ws, blob.sha256, wrong) and not wrong.exists()
    right = store.temp_path(ws)
    right.write_bytes(b"content")
    assert await store.put_from_file(ws, blob.sha256, right) and store.has(ws, blob.sha256)
    assert store.sweep_temp_files() == 0
    store.temp_path(ws)
    assert store.sweep_temp_files() == 1
