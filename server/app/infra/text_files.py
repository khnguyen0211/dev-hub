"""Line-level reads of stored files (run logs can be hundreds of MB), run in a worker thread. What is text, and in which
encoding, comes from `shared/content_kind.py`."""

import asyncio
from dataclasses import dataclass
from pathlib import Path

from app.shared.content_kind import SNIFF_BYTES, ContentKind, Sniffed, sniff
from app.shared.text import is_error_line


@dataclass(frozen=True, slots=True)
class TextScan:
    kind: ContentKind
    encoding: str | None
    line_count: int | None  # None unless text
    error_count: int

    @property
    def is_text(self) -> bool:
        return self.kind is ContentKind.TEXT


def _sniff(path: Path) -> Sniffed:
    with path.open("rb") as handle:
        return sniff(handle.read(SNIFF_BYTES))


def _scan(path: Path) -> TextScan:
    found = _sniff(path)
    if not found.is_text or found.encoding is None:
        return TextScan(found.kind, None, None, 0)
    lines = errors = 0
    with path.open("r", encoding=found.encoding, errors="replace") as handle:
        for line in handle:
            lines += 1
            if is_error_line(line):
                errors += 1
    return TextScan(found.kind, found.encoding, lines, errors)


def _slice(path: Path, from_line: int, limit: int, grep: str | None) -> list[tuple[int, str]]:
    encoding = _sniff(path).encoding or "utf-8"
    found: list[tuple[int, str]] = []
    needle = grep.lower() if grep else None
    with path.open("r", encoding=encoding, errors="replace") as handle:
        for number, line in enumerate(handle, start=1):
            if number < from_line:
                continue
            if needle is None or needle in line.lower():
                found.append((number, line.rstrip("\r\n").replace("\x00", "")[:2000]))
                if len(found) >= limit:
                    break
    return found


async def scan_text_file(path: Path) -> TextScan:
    """Kind, encoding, and for text the line and error-line counts of a stored file."""
    return await asyncio.to_thread(_scan, path)


async def read_line_slice(path: Path, from_line: int, limit: int, grep: str | None) -> list[tuple[int, str]]:
    """Lines of a stored text file, read in the encoding its first bytes show (UTF-8, UTF-8 with BOM, UTF-16)."""
    return await asyncio.to_thread(_slice, path, max(from_line, 1), limit, grep)
