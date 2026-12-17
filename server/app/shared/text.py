"""Text helpers shared by files and runs: decoding, numbered slices and error-line detection."""

import re
from collections.abc import Iterable

ERROR_LINE = re.compile(r"\b(ERROR|FATAL|Exception|Traceback)\b")


def decode_text(data: bytes) -> str | None:
    """UTF-8 text, or None for binary content (NUL byte or invalid UTF-8)."""
    if b"\x00" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def is_error_line(line: str) -> bool:
    return ERROR_LINE.search(line) is not None


def count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def number_lines(lines: Iterable[tuple[int, str]]) -> str:
    """Render (number, text) pairs as `  12 | text` lines."""
    return "\n".join(f"{n:>5} | {text.rstrip(chr(13))}" for n, text in lines)


def slice_lines(text: str, from_line: int, limit: int) -> list[tuple[int, str]]:
    """Lines `from_line` (1-based) to `from_line + limit - 1` of `text`."""
    lines = text.splitlines()
    start = max(from_line, 1) - 1
    return [(start + i + 1, line) for i, line in enumerate(lines[start : start + limit])]


def grep_lines(lines: Iterable[tuple[int, str]], needle: str, limit: int) -> list[tuple[int, str]]:
    """Up to `limit` lines containing `needle`, case-insensitive."""
    wanted = needle.lower()
    found: list[tuple[int, str]] = []
    for number, line in lines:
        if wanted in line.lower():
            found.append((number, line))
            if len(found) >= limit:
                break
    return found
