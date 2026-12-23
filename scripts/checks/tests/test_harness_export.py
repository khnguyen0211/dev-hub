"""An exported harness says nothing about this project and never takes over a file of the other one. That it works there is a step of
`check.py --full` (checks/harness_rehearsal.py)."""

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import harness_export as he
from checks.changed_paths import KEY, under
from checks.harness_config import config

# What only this project has. A shared file that names one of these would tell another project's agent something false.
WORDS = re.compile(r"dev-?hub|\bADR \d{4}|\bplan \d{3} |postgres|fastapi|akamai|scenario-eval|mcp-tool-design|\bI\d{1,2}\b", re.IGNORECASE)


class ExportTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, path: str, text: str) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def test_no_shared_or_starter_file_speaks_of_this_project(self) -> None:
        he.export(self.root, "sample-project")
        found = [f"{path.relative_to(self.root).as_posix()}:{number}: {line.strip()[:120]}"
                 for path in sorted(self.root.rglob("*")) if path.is_file()
                 for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if WORDS.search(line)]
        self.assertEqual(found, [])

    def test_a_change_of_any_exported_file_runs_the_steps_that_export_it(self) -> None:
        for step in ("check tests", "harness in an empty repository"):
            entries = config(he.ROOT)[KEY]["steps"][step]
            self.assertEqual([path for path in (*he.SHARED, *he.EMPTIED, *he.COPIED, he.TEMPLATES + "/") if not under(path, entries)], [], step)

    def test_every_shared_file_that_a_shared_file_needs_comes_along(self) -> None:
        """A path in backticks in the exported instructions exists there, or is a place where a file will be made."""
        he.export(self.root, "sample-project")
        missing = set()
        for path in [*self.root.glob("*.md"), *self.root.glob("docs/*.md"), *self.root.glob(".claude/**/*.md")]:
            for name in re.findall(r"`((?:docs|scripts|\.claude|\.githooks)/[\w./-]+\.(?:md|py|json))`", path.read_text(encoding="utf-8")):
                if not (self.root / name).exists():
                    missing.add(name)
        # The exporter and its parts stay where the harness comes from.
        self.assertEqual(missing - {"scripts/harness_export.py", "scripts/harness_fit.py", "scripts/checks/harness_rehearsal.py"}, set())

    def test_what_the_project_has_is_kept_and_a_second_run_updates_only_what_nobody_changed(self) -> None:
        self.write("CLAUDE.md", "mine")
        self.write("docs/workflow.md", "mine too")
        first = he.export(self.root, "x")
        self.assertEqual(first["kept"], ["docs/workflow.md", "CLAUDE.md"])
        self.assertEqual((self.root / "CLAUDE.md").read_text(encoding="utf-8"), "mine")

        record = self.root / he.RECORD
        old = json.loads(record.read_text(encoding="utf-8"))
        self.write("scripts/to_main.py", "an older version\n")  # what an earlier export brought
        old["shared"]["scripts/to_main.py"] = he._mark("an older version\n")
        record.write_text(json.dumps(old), encoding="utf-8")
        (self.root / "scripts" / "to_main.py").write_bytes(b"an older version\r\n")  # as git checks it out on Windows
        self.write("scripts/check.py", "changed there\n")
        second = he.export(self.root, "x")
        self.assertEqual((second["updated"], second["new"]), (["scripts/to_main.py"], []))
        self.assertEqual(second["kept"], ["docs/workflow.md", "scripts/check.py"])
        self.assertEqual((self.root / "scripts" / "check.py").read_text(encoding="utf-8"), "changed there\n")

    def test_a_file_in_another_encoding_is_kept_and_the_rest_is_remembered(self) -> None:
        self.write("docs/workflow.md", "")
        (self.root / "docs" / "workflow.md").write_bytes("é".encode("cp1252"))
        (self.root / ".gitignore").write_bytes("dist/\n".encode("utf-16"))
        done = he.export(self.root, "x")
        self.assertEqual(done["kept"], ["docs/workflow.md", ".gitignore"])
        self.assertEqual((self.root / "docs" / "workflow.md").read_bytes(), "é".encode("cp1252"))
        real = he._write
        with mock.patch.object(he, "_write", side_effect=lambda path, text: real(path, text) if path.name != "to_main.py" else 1 / 0):
            other = self.root / "other"
            other.mkdir()
            with self.assertRaises(ZeroDivisionError):
                he.export(other, "x")
        self.assertIn("scripts/check.py", json.loads((other / he.RECORD).read_text(encoding="utf-8"))["shared"])

    def test_a_shared_file_the_project_removed_stays_away(self) -> None:
        he.export(self.root, "x")
        (self.root / ".claude" / "skills" / "recover" / "SKILL.md").unlink()
        done = he.export(self.root, "x")
        self.assertEqual((done["removed there"], done["new"]), ([".claude/skills/recover/SKILL.md"], []))
        self.assertFalse((self.root / ".claude" / "skills" / "recover" / "SKILL.md").exists())

    def test_it_never_writes_into_its_own_repository_or_a_folder_that_is_not_there(self) -> None:
        with mock.patch.object(he, "export") as export, contextlib.redirect_stdout(io.StringIO()):
            for folder in (he.ROOT, he.ROOT / "docs", self.root / "missing"):
                self.assertEqual(he.main([str(folder), "--name", "x"]), 2, folder)
        export.assert_not_called()

    def test_the_small_set_is_five_documents(self) -> None:
        he.export(self.root, "x", "small")
        found = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()} - {he.RECORD}
        self.assertEqual(found, {*he.SMALL, *he.SMALL_STARTERS})
        points = (self.root / "docs" / "open-points.md").read_text(encoding="utf-8")
        self.assertIn("Next number: OP-1\n", points)
        self.assertNotIn("| OP-", points)


if __name__ == "__main__":
    unittest.main()
