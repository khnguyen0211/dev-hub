"""The folder rules (plan 005 D5.1): FolderIndex, FOLDER_RULES (R4: every rule covered), the creation table and the
rule order (clashes before creation_allowed)."""

import pytest

from app.modules.projects import structure
from app.modules.projects.domain import Role
from app.modules.projects.structure import (
    FOLDER_RULES,
    FolderCreation,
    FolderIndex,
    FolderRule,
    inherited_types,
    planned,
)
from app.shared.names import name_key

INDEX = FolderIndex.of([FolderRule("Logs", (".log", ".md")), FolderRule("Logs/FITS-782"), FolderRule("docs")])


def _creation(
    folder: str,
    *,
    creates: bool = True,
    via: str = "push",
    role: Role = Role.MEMBER,
    live: dict[str, str] | None = None,
) -> FolderCreation:
    return FolderCreation(folder, folder, f"{folder}/a.md", INDEX, live or {}, role, creates, via, "p")  # type: ignore[arg-type]


def test_every_folder_rule_is_covered_in_order() -> None:
    assert [r.__name__ for r in FOLDER_RULES] == ["no_case_clash", "no_kind_clash", "creation_allowed"]


def test_index_missing_nearest_and_keys() -> None:
    assert INDEX.missing("Logs/FITS-782/captures/raw") == ["Logs/FITS-782/captures", "Logs/FITS-782/captures/raw"]
    assert INDEX.missing("Logs") == [] and INDEX.missing("") == []
    assert INDEX.missing("logs/x") == ["logs", "logs/x"]  # another spelling is missing; no_case_clash refuses it
    assert INDEX.nearest("Logs/FITS-782/new/deeper").path == "Logs/FITS-782"
    assert INDEX.nearest("nowhere").path == ""
    assert INDEX.by_key(name_key("LOGS/fits-782")) is INDEX.get("Logs/FITS-782")
    assert INDEX.respell("logs/fits-782/New/a.md") == "Logs/FITS-782/New/a.md"


def test_copy_does_not_change_the_original() -> None:
    copy = INDEX.copy()
    copy.add(FolderRule("tmp"))
    assert copy.get("tmp") is not None and INDEX.get("tmp") is None


def test_inherited_types_and_planned_folders() -> None:
    index = INDEX.copy()
    assert inherited_types(index, "Logs/new") == (".log", ".md")
    assert inherited_types(index, "Logs/FITS-782/x") == ()  # its nearest ancestor takes every type
    made = planned(index, ["Logs/a", "Logs/a/b"])
    assert [(r.path, r.allowed_extensions) for r in made] == [
        ("Logs/a", (".log", ".md")),
        ("Logs/a/b", (".log", ".md")),
    ]
    assert index.get("Logs/a/b") is not None


def test_no_case_clash() -> None:
    assert structure.no_case_clash(_creation("tmp")) is None
    problem = structure.no_case_clash(_creation("logs"))
    assert problem is not None and problem.code == "name_case_clash"
    assert problem.cause.startswith("logs/ differs only in letter case from Logs/") and problem.fix == "Use Logs/a.md."


def test_no_kind_clash() -> None:
    assert structure.no_kind_clash(_creation("notes")) is None
    problem = structure.no_kind_clash(_creation("notes", live={"notes": "Notes"}))
    assert problem is not None and problem.code == "name_kind_clash"
    assert (
        "Notes exists as a file" in problem.cause and problem.fix == "Give the folder another name; Notes stays a file."
    )


@pytest.mark.parametrize(
    ("via", "creates", "role", "expected"),
    [
        ("push", True, Role.OWNER, None),
        ("push", True, Role.MEMBER, None),
        ("push", False, Role.OWNER, "outside_structure"),
        ("push", False, Role.MEMBER, "outside_structure"),
        ("explicit", True, Role.OWNER, None),
        ("explicit", True, Role.MEMBER, None),
        ("explicit", False, Role.OWNER, None),
        ("explicit", False, Role.MEMBER, "folder_creation_not_allowed"),
    ],
)
def test_creation_allowed_follows_the_table(via: str, creates: bool, role: Role, expected: str | None) -> None:
    problem = structure.creation_allowed(_creation("tmp", creates=creates, via=via, role=role))
    assert (problem.code if problem else None) == expected


def test_clashes_come_before_creation_allowed() -> None:
    """A misspelt folder is answered with the existing spelling even when the setting is off."""
    case = INDEX.creation_problem(
        "logs/new",
        subject="logs/new/a.md",
        role=Role.MEMBER,
        creates_folders=False,
        via="push",
        live_files={},
        project="p",
    )
    assert case is not None and case.code == "name_case_clash" and case.fix == "Use Logs/new/a.md."
    kind = INDEX.creation_problem(
        "notes",
        subject="notes/a.md",
        role=Role.MEMBER,
        creates_folders=False,
        via="push",
        live_files={"notes": "NOTES"},
        project="p",
    )
    assert kind is not None and kind.code == "name_kind_clash"


def test_creation_problem_names_the_target_folder_and_judges_parents_first() -> None:
    off = INDEX.creation_problem(
        "tmp/a/b",
        subject="tmp/a/b/x.md",
        role=Role.OWNER,
        creates_folders=False,
        via="push",
        live_files={},
        project="p",
    )
    assert (
        off is not None and off.code == "outside_structure" and off.cause.startswith("Folder tmp/a/b/ does not exist")
    )
    assert off.subject == "tmp/a/b/x.md"
    parent_is_file = INDEX.creation_problem(
        "docs/x/y",
        subject="docs/x/y",
        role=Role.OWNER,
        creates_folders=True,
        via="explicit",
        live_files={"docs/x": "docs/X"},
        project="p",
    )
    assert parent_is_file is not None and parent_is_file.code == "name_kind_clash" and "docs/X" in parent_is_file.cause
    assert (
        INDEX.creation_problem(
            "Logs/FITS-782",
            subject="x",
            role=Role.MEMBER,
            creates_folders=False,
            via="push",
            live_files={},
            project="p",
        )
        is None
    )  # nothing is missing
