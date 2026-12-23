"""The files of a repeated upload, compared with those of the stored build or run (ADR 0030)."""

import asyncio
import hashlib
from typing import BinaryIO

Digests = list[tuple[str, str]]  # (name, SHA-256) of every file, sorted


def _sha256(source: BinaryIO) -> str:
    source.seek(0)
    digest = hashlib.sha256()
    while chunk := source.read(1024 * 1024):
        digest.update(chunk)
    source.seek(0)
    return digest.hexdigest()


async def digests_of(uploads: list[tuple[str, BinaryIO]]) -> Digests:
    """Reads every upload: call it only when the key was used before, and with no transaction open."""
    return sorted([(name, await asyncio.to_thread(_sha256, source)) for name, source in uploads])
