"""The code-size guardrail of scripts/check.py: limit for hand-written code, listed generated files skipped."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from checks import harness_checks as hc  # noqa: E402

CODE = {"max_lines": 300, "suffixes": [".ts", ".js"], "skip_folders": ["out"], "generated": ["src/api-types.ts"]}


class SizeCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "CLAUDE.md").write_text("x\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "harness.json").write_text(json.dumps({"code": CODE}), encoding="utf-8")
        (self.root / "docs" / "STATE.md").write_text("x\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, head: str, lines: int) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(head + "x\n" * lines, encoding="utf-8")

    def test_long_hand_written_file_fails(self):
        self.write("src/page.ts", "", 300)
        self.assertEqual(hc.check_sizes(self.root), [])
        self.write("src/page.ts", "", 301)
        self.assertEqual(len(hc.check_sizes(self.root)), 1)

    def test_a_file_that_was_too_large_before_may_shrink_and_not_grow(self):
        code = json.dumps({"code": {**CODE, "known_large": {"src/old.ts": 900}}})
        (self.root / ".claude" / "harness.json").write_text(code, encoding="utf-8")
        self.write("src/old.ts", "", 900)
        self.assertEqual(hc.check_sizes(self.root), [])
        self.write("src/old.ts", "", 901)
        self.assertEqual(len(hc.check_sizes(self.root)), 1)

    def test_generated_file_and_build_output_are_skipped(self):
        self.write("src/api-types.ts", "/** written by a tool */\n", 3000)
        self.write("web/out/main.js", "", 3000)
        self.assertEqual(hc.check_sizes(self.root), [])

    def test_a_marker_in_a_hand_written_file_does_not_exempt_it(self):
        # Review finding: a file could opt out by writing "auto-generated" at its top.
        self.write("src/page.ts", "// auto-generated\n", 400)
        self.assertEqual(len(hc.check_sizes(self.root)), 1)


if __name__ == "__main__":
    unittest.main()
