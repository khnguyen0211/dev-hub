"""Content kind: the one place that decides whether stored bytes are text (and in which encoding), an archive or
another binary (plan 005 D5.4, D10.5; check R3).

`sniff(head)` runs `DETECTORS` in order on the first `SNIFF_BYTES` of a file; the first detector that answers wins.
Archives are known by their signature and never opened (ADR 0015). Text is UTF-8 or UTF-16 (each with or without
a BOM) or, when no other rule fits and nothing speaks for a binary, ANSI text read as cp1252 (ADR 0027). UTF-32 and
other files with NUL bytes are binary. A new kind is a `ContentKind` member and a detector here, nothing else.
"""

import codecs
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

SNIFF_BYTES = 8192


class ContentKind(StrEnum):
    TEXT = "text"
    ARCHIVE = "archive"
    BINARY = "binary"


@dataclass(frozen=True, slots=True)
class Sniffed:
    kind: ContentKind
    encoding: str | None = None  # the codec to read text with; None for archives and binaries

    @property
    def is_text(self) -> bool:
        return self.kind is ContentKind.TEXT


Detector = Callable[[bytes], Sniffed | None]

ARCHIVE_SIGNATURES = (
    b"PK\x03\x04",  # zip (also docx, xlsx, jar, apk)
    b"PK\x05\x06",  # empty zip
    b"PK\x07\x08",  # spanned zip
    b"7z\xbc\xaf\x27\x1c",  # 7-Zip
    b"Rar!\x1a\x07",  # RAR 4 and 5
    b"\x1f\x8b",  # gzip (also .tar.gz)
)
NOT_IN_TEXT = frozenset(range(32)) - {9, 10, 12, 13, 27}  # tab, ends, form feed and escape (colours) are in logs
TEXT = Sniffed(ContentKind.TEXT, "utf-8")
ARCHIVE = Sniffed(ContentKind.ARCHIVE)
BINARY = Sniffed(ContentKind.BINARY)


def archive_signature(head: bytes) -> Sniffed | None:
    return ARCHIVE if head.startswith(ARCHIVE_SIGNATURES) else None


def utf32_bom(head: bytes) -> Sniffed | None:
    """Before `text_bom`: the UTF-16 LE BOM is a prefix of the UTF-32 LE BOM."""
    return BINARY if head.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)) else None


def text_bom(head: bytes) -> Sniffed | None:
    if head.startswith(codecs.BOM_UTF8):
        return Sniffed(ContentKind.TEXT, "utf-8-sig")
    if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return Sniffed(ContentKind.TEXT, "utf-16")  # the codec reads the BOM, picks the byte order and drops it
    return None


def utf16_without_bom(head: bytes) -> Sniffed | None:
    """Windows tools write it: of each pair of bytes one is a character, the other mostly zero."""
    head = head[: len(head) // 2 * 2]
    if len(head) < 8:
        return None
    for characters, high, encoding in ((head[::2], head[1::2], "utf-16-le"), (head[1::2], head[::2], "utf-16-be")):
        # Only next to a zero is a byte an ASCII character: the dash U+2013 ends in 0x13 and is text.
        ascii_part = {c for c, h in zip(characters, high, strict=True) if h == 0}
        if high.count(0) >= 0.7 * len(high) and not NOT_IN_TEXT.intersection(ascii_part):
            return Sniffed(ContentKind.TEXT, encoding)
    return None


def nul_bytes(head: bytes) -> Sniffed | None:
    return BINARY if b"\x00" in head else None


def utf8_text(head: bytes) -> Sniffed | None:
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as exc:  # a multi-byte character cut at the end of the head is still text
        return TEXT if exc.start >= len(head) - 4 and exc.reason == "unexpected end of data" else None
    return TEXT


def damaged_utf8(head: bytes) -> Sniffed | None:
    """UTF-8 with a few bad bytes (a log cut in the middle, raw bytes from a device). In a text of an ANSI code page
    hardly any two bytes above 127 happen to form a UTF-8 character, so more good ones than bad ones tell them apart."""
    if NOT_IN_TEXT.intersection(head) or 127 in head:
        return None
    beyond_ascii = [c for c in head.decode("utf-8", errors="replace") if ord(c) > 127]
    bad = beyond_ascii.count("\ufffd")
    return TEXT if len(beyond_ascii) - bad > bad else None


def ansi_text(head: bytes) -> Sniffed | None:
    """Text of an older Windows program: no control byte, and mostly ASCII. Which code page it was cannot be known;
    cp1252 is right for western European text, and the file itself is never changed."""
    if NOT_IN_TEXT.intersection(head) or 127 in head or sum(b > 127 for b in head) > 0.3 * len(head):
        return None
    return Sniffed(ContentKind.TEXT, "cp1252")


def fallback_binary(_head: bytes) -> Sniffed | None:
    return BINARY


DETECTORS: tuple[Detector, ...] = (
    archive_signature,
    utf32_bom,
    text_bom,
    utf16_without_bom,
    nul_bytes,
    utf8_text,
    damaged_utf8,
    ansi_text,
    fallback_binary,
)


def sniff(head: bytes) -> Sniffed:
    """The kind of a file from its first bytes (at most `SNIFF_BYTES` are looked at). An empty file is empty text."""
    head = head[:SNIFF_BYTES]
    if not head:
        return TEXT
    for detector in DETECTORS:
        if (found := detector(head)) is not None:
            return found
    return BINARY  # not reached: fallback_binary always answers


def decode(data: bytes, encoding: str) -> str:
    """Text of a file `sniff` called text; undecodable bytes become U+FFFD and NUL characters are removed."""
    return data.decode(encoding, errors="replace").replace("\x00", "")
