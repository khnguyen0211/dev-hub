"""What `check.py --changed` runs on this project, for changes that once would have passed unseen (review of ADR 0033)."""

import unittest
from unittest import mock

import check


class NarrowedTest(unittest.TestCase):
    def narrowed(self, *paths: str) -> tuple[set[str], str]:
        with mock.patch.object(check.cp, "changed", return_value=list(paths)):
            steps, notes = check.narrowed(check.all_steps(), full=True)
        return {label for label, _ in steps}, " | ".join(notes)

    def test_a_page_of_the_web_runs_the_web_and_opens_that_page(self) -> None:
        with mock.patch.object(check.cc.wb, "users_of", return_value={}):  # else this test would read the web, and a change there not run it
            steps, notes = self.narrowed("web/src/features/runs/runs-page.tsx")
        self.assertIn("web pages in a browser (run-log, runs)", steps)
        self.assertFalse({"plugin unit tests", "check tests", "server integration tests (Postgres)"} & steps)
        self.assertIn("plugin unit tests", notes)
        self.assertNotIn("before the release", notes)

    def test_what_starts_the_steps_or_is_unknown_leaves_out_nothing_and_opens_every_page(self) -> None:
        everything = {label for label, _ in check.all_steps()} | {"web pages in a browser (landing, every page of the app)"}
        for path in ("scripts/checks/code_checks.py", "scripts/checks/web_browser.py", ".claude/harness.json", "new-file.toml"):
            self.assertEqual(self.narrowed(path)[0], everything, path)

    def test_what_a_green_run_on_github_does_not_make_safe_is_named(self) -> None:
        for path, command in (("clients/claude-code-plugin/devhub_cli/http.py", "e2e.py"), (".claude-plugin/marketplace.json", "e2e.py"),
                              ("web/e2e/s11-review.spec.ts", "e2e.py"), ("scripts/e2e_support/scenarios.py", "e2e.py"),
                              ("server/app/modules/projects/domain.py", "check.py --full"),
                              ("server/app/api/routes/project_users.py", "e2e.py"), ("server/app/modules/runs/service.py", "e2e.py"), ("server/migrations/versions/0099_x.py", "upgrade_rehearsal.py"),
                              ("server/app/modules/runs/service.py", "upgrade_rehearsal.py")):
            self.assertIn(command, self.narrowed(path)[1], path)


if __name__ == "__main__":
    unittest.main()
