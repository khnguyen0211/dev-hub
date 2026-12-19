"""The CLI prints UTF-8 whatever the console's code page: an agent on Windows reads `devhub --json` through a pipe,
whose default encoding there is the ANSI code page (cp1252), which cannot hold `→`, Vietnamese file names or most
other non-Latin-1 text. Found on production 2026-12-19: `devhub --json mkdir logs/X` crashed with
UnicodeEncodeError instead of printing the refusal's cause and fix."""

import io
import json
import sys
import unittest
from unittest import mock

from devhub_cli import main as cli
from devhub_cli.http import ApiError


def _cp1252_stream() -> io.TextIOWrapper:
    return io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")


def _refusal() -> ApiError:
    return ApiError(409, "conflict", "logs/ differs only in letter case from Logs/.",
                    {"problems": [{"path": "logs/X", "code": "name_case_clash", "message": "logs/ ≠ Logs/",
                                   "fix": "Use Logs/X → bản ghi"}]},
                    cause="logs/ differs only in letter case from Logs/.", fix="Use Logs/X.")


class OutputEncodingTest(unittest.TestCase):
    def _run(self, argv: list[str], exc: Exception) -> tuple[int, str, str]:
        stdout, stderr = _cp1252_stream(), _cp1252_stream()
        with mock.patch.object(sys, "stdout", stdout), mock.patch.object(sys, "stderr", stderr), \
                mock.patch.object(cli, "dispatch", side_effect=exc):
            code = cli.main(argv)
            out_stream, err_stream = sys.stdout, sys.stderr
            out_stream.flush()
            err_stream.flush()
        raw_out = out_stream.buffer.getvalue()  # type: ignore[attr-defined]
        raw_err = err_stream.buffer.getvalue()  # type: ignore[attr-defined]
        return code, raw_out.decode("utf-8"), raw_err.decode("utf-8")

    def test_json_refusal_with_non_latin_text_prints_utf8(self) -> None:
        code, out, err = self._run(["--json", "mkdir", "logs/X"], _refusal())
        self.assertEqual(code, 1)
        document = json.loads(out)
        self.assertEqual(document["problems"][0]["fix"], "Use Logs/X → bản ghi")
        self.assertIn("error: logs/ differs only in letter case", err)

    def test_text_refusal_keeps_the_arrow(self) -> None:
        code, out, err = self._run(["mkdir", "logs/X"], _refusal())
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("→ Use Logs/X → bản ghi", err)


if __name__ == "__main__":
    unittest.main()
