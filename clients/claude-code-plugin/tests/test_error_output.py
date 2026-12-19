"""How the CLI shows a server refusal (ADR 0014, plan 005 D4.4): `error:` with the cause, `fix:`, one line per problem;
the message of a 0.2.0 server as it is; `--json` carries cause, fix and problems."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from devhub_cli import main as cli
from devhub_cli.http import MAX_PROBLEM_LINES, ApiError, _api_error
from devhub_cli.output import Out

REFUSAL = {
    "error": {
        "code": "push_refused",
        "message": "The push was refused as a whole; nothing was taken: 2 problem(s). Fix each problem.",
        "cause": "The push was refused as a whole; nothing was taken: 2 problem(s).",
        "fix": "Fix each problem.",
        "details": {
            "problems": [
                {"path": "tmp/x.md", "code": "outside_structure", "message": "Folder tmp/ does not exist.",
                 "fix": "Ask an owner."},
                {"path": "", "code": "too_many_new_folders", "message": "Too many folders.", "fix": "Split it."},
            ]
        },
    }
}


def _parsed(body: dict, status: int = 422) -> ApiError:  # type: ignore[type-arg]
    return _api_error(status, json.dumps(body).encode())


class ApiErrorTest(unittest.TestCase):
    def test_lines_have_cause_fix_and_every_problem(self) -> None:
        self.assertEqual(
            _parsed(REFUSAL).lines(),
            [
                "The push was refused as a whole; nothing was taken: 2 problem(s). (push_refused, HTTP 422)",
                "fix:   Fix each problem.",
                "  - tmp/x.md [outside_structure]: Folder tmp/ does not exist. → Ask an owner.",
                "  - [too_many_new_folders]: Too many folders. → Split it.",
            ],
        )

    def test_a_0_2_0_answer_without_cause_prints_its_message(self) -> None:
        old = _parsed({"error": {"code": "forbidden", "message": "Only an owner adds folders; ask one.",
                                 "details": {"problems": [{"path": "a.md", "code": "outside_structure",
                                                           "message": "only an owner adds folders"}]}}}, 403)
        self.assertEqual(old.cause, "Only an owner adds folders; ask one.")
        self.assertIsNone(old.fix)
        self.assertEqual(old.lines(), ["Only an owner adds folders; ask one. (forbidden, HTTP 403)",
                                       "  - a.md [outside_structure]: only an owner adds folders"])

    def test_a_body_that_is_not_json_is_kept_as_text(self) -> None:
        error = _api_error(502, b"<html>Bad gateway</html>")
        self.assertEqual((error.error_code, error.cause), ("http_error", "<html>Bad gateway</html>"))
        self.assertEqual(error.problems, [])

    def test_problem_lines_are_capped_and_hints_come_last(self) -> None:
        problems = [{"path": f"p{i}", "code": "c", "message": "m"} for i in range(MAX_PROBLEM_LINES + 4)]
        error = ApiError(422, "push_refused", "m", {"problems": problems}, "Refused.", "Fix.")
        error.hints.append("Run `devhub pull`.")
        lines = error.lines()
        self.assertEqual(len(lines), 2 + MAX_PROBLEM_LINES + 2)
        self.assertEqual(lines[-2:], ["  … and 4 more", "Run `devhub pull`."])

    def test_problems_that_are_not_objects_are_ignored(self) -> None:
        self.assertEqual(ApiError(422, "x", "m", {"problems": ["a", {"code": "c"}]}).problems, [{"code": "c"}])
        self.assertEqual(ApiError(422, "x", "m", {"problems": "a"}).problems, [])


class OutputTest(unittest.TestCase):
    def _run(self, as_json: bool, error: ApiError) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(cli, "dispatch", side_effect=error), redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli.main(["--json", "whoami"] if as_json else ["whoami"])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_text_output_starts_with_error_then_fix(self) -> None:
        code, stdout, stderr = self._run(False, _parsed(REFUSAL))
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        lines = stderr.splitlines()
        self.assertTrue(lines[0].startswith("error: The push was refused as a whole"))
        self.assertEqual(lines[1], "fix:   Fix each problem.")
        self.assertEqual(len(lines), 4)

    def test_json_output_carries_cause_fix_and_problems(self) -> None:
        _, stdout, _ = self._run(True, _parsed(REFUSAL))
        document = json.loads(stdout)
        self.assertEqual(document["code"], "push_refused")
        self.assertEqual(document["cause"], "The push was refused as a whole; nothing was taken: 2 problem(s).")
        self.assertEqual(document["fix"], "Fix each problem.")
        self.assertEqual([p["code"] for p in document["problems"]], ["outside_structure", "too_many_new_folders"])
        self.assertEqual(document["status"], 422)

    def test_a_local_error_keeps_one_line(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            Out(False).error("No files to push.")
        self.assertEqual(stderr.getvalue(), "error: No files to push.\n")


if __name__ == "__main__":
    unittest.main()
