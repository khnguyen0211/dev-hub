"""Content kind (plan 005 D5.4): every detector answers and passes (R4 coverage), in the D5.4 order."""

import codecs

import pytest

from app.shared import content_kind as ck
from app.shared.content_kind import SNIFF_BYTES, ContentKind, Sniffed, decode, sniff

TEXT, ARCHIVE, BINARY = ContentKind.TEXT, ContentKind.ARCHIVE, ContentKind.BINARY

# (detector, a head it answers with this result, a head it passes on)
CASES = {
    "archive_signature": (b"PK\x03\x04rest", Sniffed(ARCHIVE), b"plain"),
    "utf32_bom": (codecs.BOM_UTF32_LE + "a".encode("utf-32-le"), Sniffed(BINARY), codecs.BOM_UTF16_LE + b"a\x00"),
    "text_bom": (codecs.BOM_UTF8 + b"x", Sniffed(TEXT, "utf-8-sig"), b"x"),
    "utf16_without_bom": ("log line".encode("utf-16-le"), Sniffed(TEXT, "utf-16-le"), b"MZ\x90\x00\x03\x00\x00\x00"),
    "nul_bytes": (b"a\x00b", Sniffed(BINARY), b"ab"),
    # b"A\xe9x": a broken character near the end that is not cut by the head's end (old rule took it as text)
    "utf8_text": ("ăâ".encode(), Sniffed(TEXT, "utf-8"), b"A\xe9x"),
    "damaged_utf8": ("Prüfstand ü ü".encode() + b"\xff ok", Sniffed(TEXT, "utf-8"), "Prüfstand".encode("cp1252")),
    "ansi_text": ("Störung".encode("cp1252"), Sniffed(TEXT, "cp1252"), b"St\xf6rung\x01"),
    "fallback_binary": (b"\xe9x", Sniffed(BINARY), None),
}


def test_every_detector_is_covered() -> None:
    assert [d.__name__ for d in ck.DETECTORS] == list(CASES)  # R4: names and the D5.4 order


@pytest.mark.parametrize("name", list(CASES))
def test_each_detector_answers_and_passes(name: str) -> None:
    detector = getattr(ck, name)
    answers, expected, passes = CASES[name]
    assert detector(answers) == expected
    if passes is not None:
        assert detector(passes) is None


@pytest.mark.parametrize(
    "head",
    [
        b"PK\x03\x04",
        b"PK\x05\x06" + b"\x00" * 18,
        b"PK\x07\x08",
        b"7z\xbc\xaf\x27\x1c",
        b"Rar!\x1a\x07\x00",
        b"\x1f\x8b\x08",
    ],
    ids=["zip", "empty zip", "spanned zip", "7z", "rar", "gzip"],
)
def test_archives_by_signature(head: bytes) -> None:
    assert sniff(head + b"\x00\x01payload").kind is ARCHIVE


def test_utf16_with_bom_is_text_in_both_byte_orders() -> None:
    for codec in ("utf-16-le", "utf-16-be"):
        bom = codecs.BOM_UTF16_LE if codec.endswith("le") else codecs.BOM_UTF16_BE
        data = bom + "ERROR boot\nOK\n".encode(codec)
        found = sniff(data)
        assert found == Sniffed(TEXT, "utf-16") and decode(data, "utf-16") == "ERROR boot\nOK\n"


def test_utf32_with_bom_is_binary_in_both_byte_orders() -> None:
    assert sniff(codecs.BOM_UTF32_LE + "hi".encode("utf-32-le")).kind is BINARY
    assert sniff(codecs.BOM_UTF32_BE + "hi".encode("utf-32-be")).kind is BINARY


GERMAN = "Prüfstand läuft, Störung an Motor 2: Überlast – Größe falsch\r\nERROR Kühlung\r\n"


@pytest.mark.parametrize("codec", ["utf-16-le", "utf-16-be"])
def test_utf16_without_bom_is_text(codec: str) -> None:
    """A log of a Windows tool; the last byte may be cut (plan 009 FR-6)."""
    for data in (GERMAN.encode(codec), GERMAN.encode(codec)[:-1]):
        assert sniff(data) == Sniffed(TEXT, codec)
    assert decode(GERMAN.encode(codec), codec) == GERMAN
    assert sniff("log".encode(codec)).kind is BINARY  # six bytes are too few to tell


def test_ansi_text_is_read_as_cp1252() -> None:
    data = GERMAN.encode("cp1252")
    assert sniff(data) == Sniffed(TEXT, "cp1252") and decode(data, "cp1252") == GERMAN


@pytest.mark.parametrize(
    "head",
    [
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x04\x00\x00\x00\x03\x00\x08\x06\x00\x00\x00",
        b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00\xb8\x00\x00\x00\x00\x00\x00\x00@\x00\x00\x00",
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01",
        bytes(range(256)) * 8,
        bytes((n * 7919) % 256 for n in range(4096)),
        bytes(range(128, 256)) * 8,
        b"\x00" * 64,
        b"\x01\x00" * 64,
    ],
    ids=["png", "exe", "jpeg", "all bytes", "mixed bytes", "high bytes", "zeros", "small numbers"],
)
def test_binaries_stay_binary(head: bytes) -> None:
    assert sniff(head).kind is BINARY


def test_utf8_bom_is_dropped_by_its_codec() -> None:
    data = codecs.BOM_UTF8 + b"# Note"
    assert decode(data, sniff(data).encoding or "") == "# Note"


def test_empty_file_is_empty_text() -> None:
    assert sniff(b"") == Sniffed(TEXT, "utf-8") and decode(b"", "utf-8") == ""


def test_a_character_cut_at_the_sniff_boundary_is_still_text() -> None:
    data = b"a" * (SNIFF_BYTES - 1) + "ă".encode()  # 2-byte character: its second byte falls outside the head
    assert sniff(data).kind is TEXT


def test_invalid_utf8_in_the_middle_is_binary_only_with_control_bytes() -> None:
    assert sniff(b"abc\xff\xfe\x01def" + b"x" * 20).kind is BINARY
    assert sniff(b"abc\xff\xfedef" + b"x" * 20) == Sniffed(TEXT, "cp1252")


def test_utf8_with_a_few_bad_bytes_keeps_its_letters() -> None:
    for text in ("Prüfstand läuft, Störung behoben\n", "Hiệu chuẩn động cơ xong\n"):
        data = text.encode() + b"raw \xfe\xff\n" + text.encode()
        assert decode(data, sniff(data).encoding or "").startswith(text)


def test_only_the_head_is_looked_at() -> None:
    assert sniff(b"a" * SNIFF_BYTES + b"\x00").kind is TEXT


def test_decode_replaces_bad_bytes_and_drops_nul() -> None:
    assert decode(b"a\xffb\x00c", "utf-8") == "a\ufffdbc"
