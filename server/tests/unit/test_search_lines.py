"""The lines a search answers (plan 009 D5.7): the ones that hold the searched words, best first, in line order."""

import time

import pytest

from app.modules.files.search_lines import best_lines, search_terms


@pytest.mark.parametrize(
    ("query", "terms"),
    [
        ("motor calibration", ["motor", "calibration"]),
        ('"clear display" ack', ["clear display", "ack"]),
        ('ack -retry -"old rule"', ["ack"]),
        ("ack or timeout OR ack", ["ack", "timeout"]),
        ('"or"', ["or"]),
        ('"never closed', ["never closed"]),
        ('"" - ', []),
        ("ack, (timeout)", ["ack", "timeout"]),
        ("Hiệu CHUẨN", ["hiệu", "chuẩn"]),
    ],
)
def test_terms_of_a_query(query: str, terms: list[str]) -> None:
    assert search_terms(query) == terms


TEXT = "\n".join(
    [
        "the ack is late",  # 1
        "clear the display",  # 2
        "package track",  # 3: "ack" only inside other words
        "wait for ack_ms, then clear display",  # 4
        "ack",  # 5
        "display ack clear",  # 6
        "hiệu chuẩn động cơ",  # 7
    ]
)


def numbers(query: str) -> list[int]:
    return [n for n, _ in best_lines(TEXT, search_terms(query))]


def test_lines_with_the_most_terms_win_and_come_in_line_order() -> None:
    assert numbers("clear display ack") == [2, 4, 6]  # 4 and 6 hold three terms, 2 is the first of those with two
    assert numbers("ack") == [1, 4, 5]


def test_a_phrase_is_one_term() -> None:
    assert numbers('"clear display"') == [4]


def test_a_word_inside_another_word_is_not_the_word() -> None:
    assert best_lines("package track\nthe ack", ["ack"]) == [(2, "the ack")]


def test_a_part_of_a_word_is_found_when_nothing_else_is() -> None:
    assert best_lines("package track", ["ack"]) == [(1, "package track")]
    assert best_lines("nothing here", ["ack"]) == []


def test_vietnamese_words() -> None:
    assert numbers("chuẩn") == [7]


def test_a_large_file_and_many_terms_take_little_time() -> None:
    text = "2026-12-23 12:00:00.123 INFO motor a b c d e f value 17 and more words of a log\n" * 25_000  # 2 MB
    many = search_terms(" ".join(f"{a}{b}" for a in "abcdefgh" for b in "0123456789")[:200])
    assert len(many) == 16
    for terms in (["motor", "calibration"], many, ["motor value", "log"]):
        started = time.perf_counter()
        best_lines(text, terms)
        assert time.perf_counter() - started < 1, terms
