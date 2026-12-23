"""Which pages a change of the web opens: never less than it can reach."""

import re
import tempfile
import unittest
from pathlib import Path

from checks import web_browser as wb


class ReachTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.features = Path(folder.name)
        for name, text in {"auth/form.tsx": "", "join/page.tsx": 'import { F } from "../auth/form";', "connect/page.tsx": 'const F = import("../../features/auth/form");',
                           "activity/table.tsx": "", "overview/page.tsx": "import { T } from '../activity/table';", "roadmap/page.tsx": 'import { O } from "../overview/page";',
                           "builds/a.test.tsx": 'import { R } from "../runs/page";', "runs/page.tsx": ""}.items():
            (self.features / name).parent.mkdir(exist_ok=True)
            (self.features / name).write_text(text, encoding="utf-8")

    def reach(self, *paths: str) -> tuple[bool, set[str] | None]:
        return wb.reach(list(paths), self.features)

    def test_the_landing_page_alone(self) -> None:
        for path in ("web/landing.html", "web/src/landing/main.ts", "web/public/landing-live.js", "web/e2e/ui/landing-text.spec.ts"):
            self.assertEqual(self.reach(path), (True, set()), path)

    def test_a_page_and_every_page_that_uses_its_code(self) -> None:
        self.assertEqual(self.reach("web/src/features/runs/page.tsx"), (False, {"runs", "run-log"}))
        self.assertEqual(self.reach("web/src/features/auth/form.tsx"), (False, {"login", "join", "connect"}))
        self.assertEqual(self.reach("web/src/features/activity/table.tsx"), (False, {"activity", "overview", "roadmap"}))

    def test_shared_code_opens_every_page_of_the_app(self) -> None:
        for path in ("web/src/components/ui/Tree.tsx", "web/src/lib/format.ts", "web/src/routes.tsx", "web/src/features/new/page.tsx", "web/e2e/support/ui-pages.ts"):
            self.assertEqual(self.reach(path), (False, None), path)

    def test_shared_styles_tools_and_unknown_files_open_everything(self) -> None:
        for path in ("web/src/styles/tokens.css", "web/package.json", "web/vite.config.ts", "web/e2e/support/layout-checks.ts", "web/new.ts"):
            self.assertEqual(self.reach(path), (True, None), path)

    def test_what_is_on_no_page_opens_none(self) -> None:
        self.assertEqual(self.reach("web/CLAUDE.md", "web/src/landing/landing.test.tsx", "web/src/components/ui/Tree.stories.tsx", "server/app/main.py",
                                    "web/e2e/s11-review.spec.ts"), (False, set()))

    def test_the_expression_finds_the_tests_and_no_others(self) -> None:
        titles = ("ui-layout.spec.ts files, normal, en", "ui-layout.spec.ts file-open, long, vi", "ui-layout.spec.ts builds, normal, en",
                  "landing.spec.ts stays light", "landing-text.spec.ts the text", "layout-checks.spec.ts a rule")
        for (landing, pages), wanted in (((False, {"files", "file-open"}), titles[:2]), ((True, set()), titles[3:5]), ((False, None), (*titles[:3], titles[5])),
                                         ((True, None), titles)):
            self.assertEqual(tuple(t for t in titles if re.search(wb.tests_for(landing, pages), t)), wanted)
        self.assertEqual(wb.tests_for(False, set()), "")


class KnownTest(unittest.TestCase):
    def test_a_new_folder_and_a_new_page_are_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp)
            for name in [*wb.PAGES, "search"]:
                (web / "src" / "features" / name).mkdir(parents=True)
            (web / "e2e" / "support").mkdir(parents=True)
            pages = [page for group in wb.PAGES.values() for page in group if page != "run-log"]
            (web / "e2e" / "support" / "ui-pages.ts").write_text(
                "".join(f'...each("{page}", "/x"),\n' for page in pages) + '{ page: "search-open", path: "/" }', encoding="utf-8")
            found = wb.check_known(web)
            self.assertEqual(len(found), 3, found)
            for part in ("features/search is missing", "'run-log' of web/e2e/support/ui-pages.ts is gone", "'search-open' of web/e2e/support/ui-pages.ts is missing"):
                self.assertIn(part, " | ".join(found))

    def test_a_walk_that_no_release_would_run_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "e2e" / "ui").mkdir(parents=True)
            for name in ("s1-a.spec.ts", "s2-b.spec.ts", "ui/page.spec.ts"):
                (Path(tmp) / "e2e" / name).write_text("", encoding="utf-8")
            found = wb.check_walks(Path(tmp), ["web/e2e/s1-a.spec.ts"])
            self.assertEqual([problem.split()[-1] for problem in found], ["web/e2e/s2-b.spec.ts"])


if __name__ == "__main__":
    unittest.main()
