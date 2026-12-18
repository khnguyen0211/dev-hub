"""Tests of the console helper: a script's output survives a cp1252 console or a redirect on Windows (plan 003 I29)."""

import io
import unittest

from checks.console import use_utf8_console


class Utf8Console(unittest.TestCase):
    def test_arrows_and_vietnamese_reach_both_streams_as_utf8(self) -> None:
        raw_out, raw_err = io.BytesIO(), io.BytesIO()
        out = io.TextIOWrapper(raw_out, encoding="cp1252")
        err = io.TextIOWrapper(raw_err, encoding="cp1252")
        with self.assertRaises(UnicodeEncodeError):
            print("POST /token → 503", file=out, flush=True)
        use_utf8_console(out, err)
        print("POST /token → 503 Tiếng Việt", file=out, flush=True)
        print("FAIL  S16 → 400", file=err, flush=True)
        self.assertIn("→ 503 Tiếng Việt".encode(), raw_out.getvalue())
        self.assertIn("→ 400".encode(), raw_err.getvalue())

    def test_a_stream_without_reconfigure_is_left_alone(self) -> None:
        use_utf8_console(io.StringIO(), io.StringIO())  # e.g. pytest's capture: nothing to do, no error


if __name__ == "__main__":
    unittest.main()
