"""The body of an upload: one JSON part and one part per file, streamed, with its exact length known before it starts."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from devhub_cli.config import CliError

CHUNK = 1024 * 1024


@dataclass(frozen=True)
class Upload:
    """One file part: the name the server stores and the local file it streams from."""

    field: str
    filename: str
    path: Path


def multipart_body(boundary: str, field: str, meta: bytes, uploads: list[Upload]
                   ) -> tuple[Iterator[bytes], dict[str, str]]:
    """The body and its headers, measured now: a log may have grown since the last try."""
    head = _part_header(boundary, field, None, "application/json") + meta + b"\r\n"
    parts = [(_part_header(boundary, u.field, u.filename, "application/octet-stream"), u.path, _size(u.path))
             for u in uploads]
    tail = f"--{boundary}--\r\n".encode()
    length = len(head) + len(tail) + sum(len(header) + size + 2 for header, _, size in parts)

    def chunks() -> Iterator[bytes]:
        yield head
        for header, path, size in parts:
            yield header
            yield from _content(path, size)
            yield b"\r\n"
        yield tail

    return chunks(), {"Content-Type": f"multipart/form-data; boundary={boundary}", "Content-Length": str(length)}


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError as exc:
        raise _unreadable(path, exc) from exc


def _content(path: Path, size: int) -> Iterator[bytes]:
    """The first `size` bytes of the file: what a running program adds meanwhile is not part of this upload."""
    left = size
    try:
        with path.open("rb") as handle:
            while left and (chunk := handle.read(min(CHUNK, left))):
                left -= len(chunk)
                yield chunk
    except OSError as exc:  # said as what it is: seen as a broken connection it would be tried again
        raise _unreadable(path, exc) from exc
    if left:
        raise CliError(f"{path} became shorter while it was sent; nothing was stored. Run the command again.")


def _unreadable(path: Path, exc: OSError) -> CliError:
    return CliError(f"Cannot read {path}: {exc.strerror or exc}. Nothing was stored.")


def _part_header(boundary: str, field: str, filename: str | None, content_type: str) -> bytes:
    disposition = f'form-data; name="{field}"'
    if filename is not None:
        safe = filename.replace('"', "_").replace("\r", "_").replace("\n", "_")
        disposition += f'; filename="{safe}"'
    return (f"--{boundary}\r\nContent-Disposition: {disposition}\r\n"
            f"Content-Type: {content_type}\r\n\r\n").encode()
