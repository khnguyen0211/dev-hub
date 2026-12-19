"""Every problem catalog: codes unique across modules, templates formattable, causes and fixes well formed (D2.2).

Catalogs are found by walking `app.modules.*.problems` plus `app.shared.problems`, so a new module's catalog is
checked without editing this test.
"""

import importlib
import pkgutil
import re

import pytest

import app.modules
from app.shared import problems as shared
from app.shared.problems import Catalog, Problem, ProblemSpec

SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")


def _catalogs() -> list[Catalog]:
    found = [shared.COMMON]
    for module in pkgutil.iter_modules(app.modules.__path__):
        try:
            loaded = importlib.import_module(f"app.modules.{module.name}.problems")
        except ModuleNotFoundError:
            continue
        found += [value for value in vars(loaded).values() if isinstance(value, Catalog)]
    return found


CATALOGS = _catalogs()
SPECS = [(catalog.name, spec) for catalog in CATALOGS for spec in catalog.specs()]


def test_catalogs_are_found() -> None:
    assert {c.name for c in CATALOGS} >= {"common", "files", "projects"}


def test_codes_are_unique_across_every_catalog() -> None:
    codes = [spec.code for _, spec in SPECS]
    assert len(codes) == len(set(codes)), sorted(c for c in codes if codes.count(c) > 1)


def test_a_catalog_refuses_a_code_declared_twice() -> None:
    with pytest.raises(ValueError, match="declared twice"):
        Catalog("x", ProblemSpec("a_b", "c.", "f."), ProblemSpec("a_b", "c2.", "f2."))


@pytest.mark.parametrize(("catalog", "spec"), SPECS, ids=[spec.code for _, spec in SPECS])
def test_every_template_formats_and_reads_well(catalog: str, spec: ProblemSpec) -> None:
    assert SNAKE.match(spec.code), f"{catalog}: {spec.code} is not snake_case"
    values = {name: f"<{name}>" for name in spec.fields()}
    cause, fix = spec.cause.format(**values), spec.fix.format(**values)
    assert cause and fix
    # A template that delegates its text ("{remedy}") is a full sentence once filled; the others end with a period.
    if spec.cause.strip() != "{reason}":
        assert cause.rstrip().endswith((".", ")", "<reason>.")), f"{spec.code}: cause must end with '.'"
    if not re.fullmatch(r"\{\w+\}", spec.fix):
        assert fix.endswith("."), f"{spec.code}: fix must end with '.'"
        assert fix[0].isupper() or fix[0] == "<", f"{spec.code}: fix starts with a verb in capitals"


def test_problem_formats_values_and_keeps_its_subject() -> None:
    problem = shared.COMMON.problem("name_case_clash", "Logs/a.md", name="logs", existing="Logs", suggestion="Logs")
    assert problem == Problem(
        "name_case_clash",
        "Logs/a.md",
        "logs differs only in letter case from Logs, which exists; names ignore letter case so that Windows never "
        "overwrites one with the other.",
        "Use Logs.",
    )
    assert problem.to_dict() == {
        "path": "Logs/a.md",
        "code": "name_case_clash",
        "message": problem.cause,
        "fix": "Use Logs.",
    }
    assert problem.line().startswith("- Logs/a.md [name_case_clash]: logs differs") and problem.line().endswith(
        "Fix: Use Logs."
    )


def test_a_missing_value_is_a_key_error() -> None:
    with pytest.raises(KeyError):
        shared.COMMON.problem("name_case_clash", "x", name="x")


def test_a_problem_without_subject_has_no_leading_path() -> None:
    assert Problem("c", "", "Cause.", "Fix it.").line() == "- [c]: Cause. Fix: Fix it."
