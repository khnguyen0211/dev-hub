"""Tests of the one-place-per-decision checks (plan 005 D2.3): each rule fails on a violating sample and passes on a
clean one, and a rule waits until the file that owns its decision exists."""

import tempfile
import unittest
from pathlib import Path

from checks import single_place_checks as sp


class ContentKindTest(unittest.TestCase):
    def test_signature_outside_content_kind_fails(self) -> None:
        for literal in ('b"\\x00"', 'b"PK\\x03\\x04"', 'b"\\x1f\\x8b"', 'b"\\xff\\xfe"', 'b"7z\\xbc\\xaf\\x27\\x1c"'):
            with self.subTest(literal=literal):
                problems = sp.check_content_kind("server/app/infra/text_files.py", f"ok = {literal} in head\n")
                self.assertEqual(len(problems), 1, problems)

    def test_codecs_bom_outside_content_kind_fails(self) -> None:
        source = "import codecs\nx = head.startswith(codecs.BOM_UTF8)\n"
        self.assertEqual(len(sp.check_content_kind("server/app/modules/runs/service.py", source)), 1)

    def test_content_kind_itself_passes(self) -> None:
        self.assertEqual(sp.check_content_kind(sp.CONTENT_KIND, 'ZIP = b"PK\\x03\\x04"\n'), [])

    def test_other_bytes_pass(self) -> None:
        self.assertEqual(sp.check_content_kind("server/app/api/uploads.py", 'b = b"--boundary"\n'), [])


class PureTest(unittest.TestCase):
    def test_infra_import_fails(self) -> None:
        source = "from app.infra.db import write_or_conflict\n"
        self.assertEqual(len(sp.check_pure("server/app/modules/files/push_rules.py", source)), 1)

    def test_service_and_sqlalchemy_imports_fail(self) -> None:
        source = "from app.modules.projects.service import ProjectsService\nimport sqlalchemy\n"
        self.assertEqual(len(sp.check_pure("server/app/modules/projects/structure.py", source)), 2)

    def test_shared_and_domain_imports_pass(self) -> None:
        source = "from app.shared.problems import Problem\nfrom app.modules.projects.domain import parent_of\n"
        self.assertEqual(sp.check_pure("server/app/modules/files/push_rules.py", source), [])


class CasefoldTest(unittest.TestCase):
    def test_casefold_outside_names_fails(self) -> None:
        self.assertEqual(len(sp.check_casefold("server/app/modules/files/domain.py", "k = p.casefold()\n")), 1)

    def test_names_itself_passes(self) -> None:
        self.assertEqual(sp.check_casefold(sp.NAMES, "k = p.casefold()\n"), [])


class LineAndErrorRuleTest(unittest.TestCase):
    ELSEWHERE = "server/app/modules/files/reads.py"

    def test_splitting_or_counting_lines_elsewhere_fails(self) -> None:
        for source in ("x = t.splitlines()\n", 'x = t.count("\\n")\n'):
            self.assertEqual(len(sp.check_line_split(self.ELSEWHERE, source)), 1, source)
            self.assertEqual(sp.check_line_split(sp.TEXT, source), [])

    def test_other_counts_pass(self) -> None:
        self.assertEqual(sp.check_line_split(self.ELSEWHERE, 'x = p.count("/")\ny = split_lines(t)\n'), [])

    def test_a_second_error_rule_fails(self) -> None:
        source = 'E = re.compile(r"\\b(ERROR|FATAL)\\b")\n'
        self.assertEqual(len(sp.check_error_rule(self.ELSEWHERE, source)), 1)
        self.assertEqual(sp.check_error_rule(sp.ERROR_LINES, source), [])
        self.assertEqual(sp.check_error_rule(self.ELSEWHERE, 'x = "an ERROR of the user"\n'), [])


class LogExtraTest(unittest.TestCase):
    def test_extra_without_fields_fails(self) -> None:
        for extra in ('{"code": 1}', '{"fields": {}, "code": 1}', "values"):
            self.assertEqual(len(sp.check_log_extra("server/app/infra/db.py", f'log.info("x", extra={extra})\n')), 1, extra)

    def test_fields_and_calls_that_do_not_log_pass(self) -> None:
        for source in ('log.info("x", extra={"fields": {"code": 1}})\n', 'log.info("x")\n', 'router.post("/x", extra=1)\n'):
            self.assertEqual(sp.check_log_extra("server/app/infra/db.py", source), [], source)


class TreeRoleTest(unittest.TestCase):
    def test_second_tree_fails(self) -> None:
        source = '<ul className="tree" role="tree" aria-label="Runs">\n'
        self.assertEqual(len(sp.check_tree_role("web/src/features/runs/runs-explorer.tsx", source)), 1)

    def test_tree_component_passes(self) -> None:
        self.assertEqual(sp.check_tree_role(sp.TREE, '<ul role="tree">\n'), [])

    def test_treeitem_passes(self) -> None:
        self.assertEqual(sp.check_tree_role("web/src/x.tsx", '<li role="treeitem">\n'), [])


class GatingTest(unittest.TestCase):
    def _tree(self, files: dict[str, str]) -> Path:
        root = Path(tempfile.mkdtemp())
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def test_rules_wait_for_their_owner_file(self) -> None:
        root = self._tree({"server/app/shared/text.py": 'x = b"\\x00"\ny = s.casefold()\n',
                           "web/src/features/runs/runs-explorer.tsx": '<ul role="tree">\n'})
        self.assertEqual(sp.check_single_places(root), [])

    def test_rules_apply_once_the_owner_file_exists(self) -> None:
        root = self._tree({"server/app/shared/text.py": 'x = b"\\x00"\ny = s.casefold()\n',
                           sp.CONTENT_KIND: "", sp.NAMES: "", sp.TREE_MODEL: "",
                           "web/src/features/runs/runs-explorer.tsx": '<ul role="tree">\n'})
        self.assertEqual(len(sp.check_single_places(root)), 3)

    def test_pure_file_checked_when_present(self) -> None:
        root = self._tree({"server/app/modules/records/domain.py": "from app.infra.storage import x\n"})
        self.assertEqual(len(sp.check_single_places(root)), 1)


if __name__ == "__main__":
    unittest.main()
