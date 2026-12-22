"""One rule for a line (plan 009 D5.4): `\\n`, `\\r\\n` and `\\r` end a line, nothing else, as in a text file."""

from pathlib import Path

import pytest

from app.infra.text_files import read_line_slice, scan_text_file
from app.shared.text import count_lines, slice_lines, split_lines

CASES = {
    "empty": ("", []),
    "no end": ("a\nb", ["a", "b"]),
    "with an end": ("a\nb\n", ["a", "b"]),
    "empty lines": ("\n\na\n\n", ["", "", "a", ""]),
    "windows": ("a\r\nb\r\n", ["a", "b"]),
    "old mac": ("a\rb\r", ["a", "b"]),
    "mixed": ("a\r\nb\rc\nd", ["a", "b", "c", "d"]),
    "form feed": ("page one\fpage two\nend", ["page one\fpage two", "end"]),
    "vertical tab, file separator": ("a\vb\x1cc\n", ["a\vb\x1cc"]),
    "line separator": ("a\u2028b\u2029c\x85d\ne", ["a\u2028b\u2029c\x85d", "e"]),
}


@pytest.mark.parametrize("name", CASES)
def test_split_count_and_slice_agree(name: str) -> None:
    text, lines = CASES[name]
    assert split_lines(text) == lines
    assert count_lines(text) == len(lines)
    assert slice_lines(text, 1, 99) == list(enumerate(lines, start=1))


@pytest.mark.parametrize("name", CASES)
async def test_a_stored_log_has_the_same_lines(name: str, tmp_path: Path) -> None:
    text, lines = CASES[name]
    path = tmp_path / "a.log"
    path.write_bytes(text.encode())
    assert (await scan_text_file(path)).line_count == len(lines)
    assert await read_line_slice(path, 1, 99, None) == list(enumerate(lines, start=1))
