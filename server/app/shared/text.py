"""Lines of text, shared by files, builds and runs: what a line is, how many there are, numbered slices (plan 009 D5.4).
Whether bytes are text, and in which encoding, is decided by `shared/content_kind.py`; what an error line is, by
`shared/error_lines.py`."""

import io
from collections.abc import Iterable


def split_lines(text: str) -> list[str]:
    """The lines without their ends. `\\n`, `\\r\\n` and `\\r` end a line, as in a file opened as text
    (`infra/text_files.py`); a form feed or U+2028, where `str.splitlines` cuts too, does not."""
    return [line.removesuffix("\n") for line in io.StringIO(text, newline=None)]


def count_lines(text: str) -> int:
    return len(split_lines(text))


def number_lines(lines: Iterable[tuple[int, str]]) -> str:
    """Render (number, text) pairs as `  12 | text` lines."""
    return "\n".join(f"{n:>5} | {text.rstrip(chr(13))}" for n, text in lines)


def slice_lines(text: str, from_line: int, limit: int) -> list[tuple[int, str]]:
    """Lines `from_line` (1-based) to `from_line + limit - 1` of `text`."""
    lines = split_lines(text)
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
