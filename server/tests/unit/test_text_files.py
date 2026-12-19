"""Line reads of stored files in the encoding content_kind finds (plan 005 T5): UTF-8, UTF-8 with BOM, UTF-16."""

import codecs
from pathlib import Path

from app.infra.text_files import read_line_slice, scan_text_file
from app.shared.content_kind import ContentKind

LOG = "INFO start\nERROR boot failed\nINFO retry\nFATAL gave up\n"


def _write(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


async def test_utf16_log_is_counted_and_sliced(tmp_path: Path) -> None:
    path = _write(tmp_path, "bench.log", codecs.BOM_UTF16_LE + LOG.encode("utf-16-le"))
    scan = await scan_text_file(path)
    assert (scan.kind, scan.encoding, scan.line_count, scan.error_count) == (ContentKind.TEXT, "utf-16", 4, 2)
    assert await read_line_slice(path, 2, 2, None) == [(2, "ERROR boot failed"), (3, "INFO retry")]
    assert await read_line_slice(path, 1, 10, "fatal") == [(4, "FATAL gave up")]


async def test_utf8_bom_is_not_part_of_the_first_line(tmp_path: Path) -> None:
    path = _write(tmp_path, "a.log", codecs.BOM_UTF8 + LOG.encode())
    assert (await read_line_slice(path, 1, 1, None)) == [(1, "INFO start")]
    assert (await scan_text_file(path)).encoding == "utf-8-sig"


async def test_archive_and_binary_are_not_counted(tmp_path: Path) -> None:
    archive = await scan_text_file(_write(tmp_path, "logs.zip", b"PK\x03\x04" + b"\x00" * 30))
    binary = await scan_text_file(_write(tmp_path, "dump.bin", b"\x00\x01\x02"))
    assert (archive.kind, archive.line_count, archive.is_text) == (ContentKind.ARCHIVE, None, False)
    assert (binary.kind, binary.error_count) == (ContentKind.BINARY, 0)


async def test_empty_file_is_text_without_lines(tmp_path: Path) -> None:
    scan = await scan_text_file(_write(tmp_path, "empty.log", b""))
    assert scan.is_text and scan.line_count == 0
