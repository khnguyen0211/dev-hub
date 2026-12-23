"""A list that ends in silence is found: in the contract, and in a web hook that ignores the next page (plan 009 I13, I16)."""

import json
import tempfile
import unittest
from pathlib import Path

from checks import contract_checks as cc


def make_root(root: Path, rest_args: list[str], tool_args: list[str], hook: str, exceptions: dict | None = None) -> Path:
    (root / "contracts").mkdir()
    get = {"parameters": [{"name": n, "in": "query"} for n in rest_args]}
    (root / "contracts" / "openapi.json").write_text(json.dumps({"paths": {"/runs": {"get": get}}}), encoding="utf-8")
    tool = {"name": "list_runs", "inputSchema": {"properties": {n: {} for n in tool_args}}}
    (root / "contracts" / "mcp-tools.json").write_text(json.dumps({"tools": [tool]}), encoding="utf-8")
    (root / "web" / "src" / "api").mkdir(parents=True)
    (root / "web" / "src" / "api" / "use-runs.ts").write_text(hook, encoding="utf-8")
    (root / ".claude").mkdir()
    (root / ".claude" / "harness.json").write_text(json.dumps({"contracts": exceptions or {}}), encoding="utf-8")
    return root


FIRST_PAGE = 'api.GET("/runs", { params: { query: { limit: 100 } } })'
ALL_PAGES = 'api.GET("/runs", { params: { query: { limit: 100, cursor: pageParam } } })'


class ContractChecksTest(unittest.TestCase):
    def check(self, *args, **kwargs) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            return cc.check_contracts(make_root(Path(tmp), *args, **kwargs))

    def test_a_limit_with_a_way_on_that_the_web_uses_passes(self) -> None:
        self.assertEqual(self.check(["limit", "cursor"], ["limit", "before"], ALL_PAGES), [])

    def test_a_limit_without_a_way_on_fails_for_rest_and_mcp(self) -> None:
        problems = self.check(["limit"], ["limit", "project"], FIRST_PAGE)
        self.assertEqual([p.split(" ")[0] for p in problems], ["/runs", "list_runs"])

    def test_a_hook_that_never_asks_for_the_next_page_fails(self) -> None:
        problems = self.check(["limit", "cursor"], ["project"], FIRST_PAGE)
        self.assertEqual(len(problems), 1)
        self.assertIn("web/src/api/use-runs.ts: /runs can continue (cursor)", problems[0])

    def test_the_call_counts_not_another_word_in_the_file(self) -> None:
        hook = 'import { api } from "@/lib/api";\nconst cursor: string = "";\n' + FIRST_PAGE
        self.assertEqual(len(self.check(["limit", "cursor", "from"], ["project"], hook)), 1)
        self.assertEqual(len(self.check(["limit", "cursor"], ["project"], ALL_PAGES + ";\n" + FIRST_PAGE)), 1)

    def test_where_a_call_ends_and_how_it_is_written(self) -> None:
        after = "; const other = { cursor: 1 };"
        for arguments in ('{ params: { query: { limit: 1, q: ":)" } } }', "{ params: { query: { limit: 1, q: `:( ${x}` } } }",
                          "{ params: { query: { limit: 1 } } } /* cursor: later ) */", "{ params: { query: { limit: 1, q: ':)' } } }", "{ limit: 1 // cursor: isn't asked )\n }"):
            self.assertEqual(len(self.check(["limit", "cursor"], ["project"], f'api.GET("/runs", {arguments}){after}')), 1, arguments)
        for quoted in ("':)'", '":)"', "`:)`", "/* :) */ 1"):
            call = f'api.GET("/runs", {{ params: {{ query: {{ q: {quoted}, cursor: next }} }} }})'
            self.assertEqual(self.check(["limit", "cursor"], ["project"], call), [], quoted)
        for call in ('api.GET<Runs>("/runs", ', "api.GET(`/runs`, ", "api.GET(\n  '/runs', "):
            self.assertEqual(len(self.check(["limit", "cursor"], ["project"], call + "{ params: { query: { limit: 1 } } })")), 1, call)

    def test_the_web_may_show_the_first_page_only_with_a_reason(self) -> None:
        allowed = {"web_first_page_only": {"/runs": "the newest five on the overview"}}
        self.assertEqual(self.check(["limit", "cursor"], ["project"], FIRST_PAGE, exceptions=allowed), [])

    def test_an_exception_needs_a_reason_and_something_to_except(self) -> None:
        good = {"no_way_on": {"/runs": "OP-1"}}
        self.assertEqual(self.check(["limit"], ["project"], FIRST_PAGE, exceptions=good), [])
        problems = self.check(["limit"], ["project"], FIRST_PAGE, exceptions={"no_way_on": {"/runs": "", "/gone": "OP-2"}})
        self.assertEqual(len(problems), 2)


if __name__ == "__main__":
    unittest.main()
