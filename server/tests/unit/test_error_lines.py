"""What counts as an error line (plan 009 D5.5, ADR 0027); the web reads the same list in `error-line.test.ts`."""

import json
import time
from pathlib import Path

import pytest

from app.shared.error_lines import is_error_line

EXAMPLES = json.loads((Path(__file__).parents[1] / "fixtures" / "error_lines.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("line", EXAMPLES["error"])
def test_an_error_line_counts(line: str) -> None:
    assert is_error_line(line)


@pytest.mark.parametrize("line", EXAMPLES["not_error"])
def test_a_line_that_only_names_errors_does_not(line: str) -> None:
    assert not is_error_line(line)


@pytest.mark.parametrize(
    "line",
    [
        "error" * 400_000,
        " 0" * 1_000_000,
        "error" + " " * 2_000_000,
        "level" + "=" * 2_000_000,
        "[error " * 300_000,
        "0 ERROR" + " " * 2_000_000,
        "0 ERROR " * 250_000,
    ],
    ids=["one word", "zeros", "spaces", "equal signs", "open brackets", "zero and spaces", "zero errors"],
)
def test_a_line_of_two_megabytes_is_judged_at_once(line: str) -> None:
    started = time.perf_counter()
    is_error_line(line)
    assert time.perf_counter() - started < 0.1  # a file holds many lines
