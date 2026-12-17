"""Line-level reads of stored text files (run logs can be hundreds of MB), run in a worker thread."""

import asyncio
from dataclasses import dataclass
from pathlib import Path

from app.shared.text import is_error_line

SNIFF = 8192


@dataclass(frozen=True, slots=True)
class TextScan:
    is_text: bool
    line_count: int | None
    error_count: int


def _looks_text(path: Path) -> bool:
    with path.open("rb") as handle:
        head = handle.read(SNIFF)
    if b"\x00" in head:
        return False
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as exc:  # a multi-byte character cut at the sniff boundary is still text
        return exc.start >= len(head) - 4
    return True


def _scan(path: Path) -> TextScan:
    if not _looks_text(path):
        return TextScan(False, None, 0)
    lines = errors = 0
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            lines += 1
            if is_error_line(line):
                errors += 1
    return TextScan(True, lines, errors)


def _slice(path: Path, from_line: int, limit: int, grep: str | None) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    needle = grep.lower() if grep else None
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, start=1):
            if number < from_line:
                continue
            if needle is None or needle in line.lower():
                found.append((number, line.rstrip("\r\n")[:2000]))
                if len(found) >= limit:
                    break
    return found


async def scan_text_file(path: Path) -> TextScan:
    return await asyncio.to_thread(_scan, path)


async def read_line_slice(path: Path, from_line: int, limit: int, grep: str | None) -> list[tuple[int, str]]:
    return await asyncio.to_thread(_slice, path, max(from_line, 1), limit, grep)
