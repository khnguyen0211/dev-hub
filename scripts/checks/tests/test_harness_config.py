"""The configuration of the harness: what is missing or of the wrong kind is named, never replaced in silence."""

import json
import tempfile
import unittest
from pathlib import Path

from checks import harness_config as cfg
from checks.tests.test_ledger_checks import CONFIG

ROOT = Path(__file__).resolve().parents[3]


class ConfigTest(unittest.TestCase):
    def problems(self, text: str | None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".claude").mkdir()
            if text is not None:
                (Path(tmp) / cfg.FILE).write_text(text, encoding="utf-8")
            return cfg.check_config(Path(tmp))

    def test_the_file_of_this_project_is_complete(self) -> None:
        self.assertEqual(cfg.check_config(ROOT), [])

    def test_no_file_broken_json_or_another_type_is_one_problem(self) -> None:
        for text in (None, "{", "[]"):
            self.assertEqual(len(self.problems(text)), 1, text)

    def test_each_missing_part_is_named(self) -> None:
        self.assertEqual(self.problems(json.dumps(CONFIG)), [])
        for key in ("git", "guard", "lanes", "risky", "promises_from_plan", "open_points_from_journal"):
            found = self.problems(json.dumps({k: v for k, v in CONFIG.items() if k != key}))
            self.assertEqual(len(found), 1, key)
            self.assertIn(key, found[0])
        for key in CONFIG["code"]:
            code = {k: v for k, v in CONFIG["code"].items() if k != key}
            self.assertIn(f"code.{key}", self.problems(json.dumps({**CONFIG, "code": code}))[0])

    def test_a_value_of_the_wrong_kind_is_named(self) -> None:
        for wrong in ({"git": {"work_branch": "", "release_branch": "main"}}, {"lanes": {"web": []}}, {"lanes": {"web": "web"}},
                      {"risky": {"data": "server/"}}, {"promises_from_plan": "10"}, {"code": {**CONFIG["code"], "max_lines": 0}},
                      {"code": {**CONFIG["code"], "folders": []}}, {"code": {**CONFIG["code"], "known_large": {"a.py": "900"}}},
                      {"tests_by_path": None}, {"tests_by_path": {"steps": {}}}, {"tests_by_path": {"steps": {"unit": []}, "no_slow_step": []}},
                      {"tests_by_path": {"steps": {}, "no_slow_step": [], "complete_before_release": [{"paths": ["a/"]}]}},
                      {"tests_by_path": {"steps": {}, "no_slow_step": [], "runs_everything": "a/"}},
                      {"guard": {"ask_commands": ["("]}}, {"guard": {"ask_commands": "rm"}}):
            self.assertEqual(len(self.problems(json.dumps({**CONFIG, **wrong}))), 1, wrong)


if __name__ == "__main__":
    unittest.main()
