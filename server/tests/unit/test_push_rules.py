"""The push rules and plan_push (plan 005 D5.1): every rule of PUSH_RULES and PUSH_BATCH_RULES (R4), and whole
pushes that create folders, clash, or are refused."""

import pytest

from app.modules.files import push_rules
from app.modules.files.domain import CurrentFile, PushContext, PushItem, plan_push
from app.modules.files.push_rules import PUSH_BATCH_RULES, PUSH_RULES, PushState
from app.modules.projects.domain import Role
from app.modules.projects.structure import MAX_NEW_FOLDERS, FolderIndex, FolderRule

SHA = "a" * 64
FOLDERS = [FolderRule("knowledge", (".md",)), FolderRule("Logs", (".log", ".md", ".zip")), FolderRule("logs-old")]


def _ctx(
    *,
    creates: bool = True,
    role: Role = Role.MEMBER,
    live: dict[str, str] | None = None,
    current: dict[str, CurrentFile] | None = None,
    max_bytes: int = 100,
) -> PushContext:
    return PushContext(FolderIndex.of(FOLDERS), live or {}, current or {}, creates, role, max_bytes, "sample-project")


def _item(path: str, sha: str = SHA, size: int = 1, base: int | None = None) -> PushItem:
    return PushItem(path, sha, size, base)


def _codes(items: list[PushItem], ctx: PushContext | None = None) -> list[str]:
    return [p.code for p in plan_push(items, ctx or _ctx()).problems]


def _state(ctx: PushContext, *earlier: str) -> PushState:
    state = PushState(index=ctx.folders.copy())
    for path in earlier:
        state.seen.add(path)
        state.remember(path)
    return state


COVERED = {
    "listed_once",
    "valid_path",
    "valid_sha256",
    "no_case_clash_with_push",
    "file_name_free",
    "folder_available",
    "type_allowed",
    "within_size",
    "not_stale",
    "new_folder_limit",
}


def test_every_rule_is_covered_in_order() -> None:
    names = [r.__name__ for r in PUSH_RULES] + [r.__name__ for r in PUSH_BATCH_RULES]
    assert set(names) == COVERED
    assert names[:4] == ["listed_once", "valid_path", "valid_sha256", "no_case_clash_with_push"]
    assert names[4:9] == ["file_name_free", "folder_available", "type_allowed", "within_size", "not_stale"]


def test_listed_once() -> None:
    ctx = _ctx()
    assert push_rules.listed_once(_item("knowledge/a.md"), ctx, _state(ctx)) is None
    problem = push_rules.listed_once(_item("knowledge/a.md"), ctx, _state(ctx, "knowledge/a.md"))
    assert problem is not None and problem.code == "listed_twice"


@pytest.mark.parametrize("path", ["", "../x.md", "a//b.md", "/abs.md", "a\\b.md"])
def test_valid_path_refuses(path: str) -> None:
    ctx = _ctx()
    problem = push_rules.valid_path(_item(path), ctx, _state(ctx))
    assert problem is not None and problem.code == "invalid_path"
    assert push_rules.valid_path(_item("knowledge/ok.md"), ctx, _state(ctx)) is None


@pytest.mark.parametrize("sha", ["A" * 64, "a" * 63, "g" * 64, ""])
def test_valid_sha256_refuses(sha: str) -> None:
    ctx = _ctx()
    problem = push_rules.valid_sha256(_item("knowledge/a.md", sha), ctx, _state(ctx))
    assert problem is not None and problem.code == "invalid_sha256"
    assert push_rules.valid_sha256(_item("knowledge/a.md"), ctx, _state(ctx)) is None


def test_no_case_clash_with_push() -> None:
    ctx = _ctx()
    assert push_rules.no_case_clash_with_push(_item("New/b.md"), ctx, _state(ctx, "New/a.md")) is None
    case = push_rules.no_case_clash_with_push(_item("new/b.md"), ctx, _state(ctx, "New/a.md"))
    assert case is not None and case.code == "name_case_clash" and case.fix == "Use New/b.md."
    file_where_folder = push_rules.no_case_clash_with_push(_item("New"), ctx, _state(ctx, "New/a.md"))
    assert file_where_folder is not None and file_where_folder.code == "name_kind_clash"
    assert file_where_folder.fix == "Put the file inside New/ or give it another name."
    folder_where_file = push_rules.no_case_clash_with_push(_item("notes/a.md"), ctx, _state(ctx, "Notes"))
    assert folder_where_file is not None and folder_where_file.code == "name_kind_clash"
    assert folder_where_file.fix == "Give the folder another name; Notes stays a file."


def test_file_name_free() -> None:
    ctx = _ctx(live={"knowledge/a.md": "knowledge/A.md"})
    assert push_rules.file_name_free(_item("knowledge/b.md"), ctx, _state(ctx)) is None
    case = push_rules.file_name_free(_item("knowledge/a.md"), ctx, _state(ctx))
    assert case is not None and case.code == "name_case_clash" and case.fix == "Use knowledge/A.md."
    same = _ctx(live={"knowledge/a.md": "knowledge/a.md"})
    assert push_rules.file_name_free(_item("knowledge/a.md"), same, _state(same)) is None  # an update
    folder = push_rules.file_name_free(_item("LOGS"), ctx, _state(ctx))
    assert folder is not None and folder.code == "name_kind_clash" and "Logs/ exists as a folder" in folder.cause


def test_folder_available_asks_the_folder_rules() -> None:
    on, off = _ctx(), _ctx(creates=False)
    assert push_rules.folder_available(_item("Logs/new/a.log"), on, _state(on)) is None
    refused = push_rules.folder_available(_item("Logs/new/a.log"), off, _state(off))
    assert refused is not None and refused.code == "outside_structure"
    assert push_rules.folder_available(_item("Logs/a.log"), off, _state(off)) is None  # the folder exists


def test_type_allowed_uses_existing_or_inherited_types() -> None:
    ctx = _ctx()
    assert push_rules.type_allowed(_item("knowledge/a.md"), ctx, _state(ctx)) is None
    refused = push_rules.type_allowed(_item("knowledge/sub/r.log"), ctx, _state(ctx))  # inherits .md only
    assert refused is not None and refused.code == "type_not_allowed"
    assert refused.cause == "Folder knowledge/sub/ takes only .md; knowledge/sub/r.log is .log."
    bare = push_rules.type_allowed(_item("knowledge/Makefile"), ctx, _state(ctx))
    assert bare is not None and "is a file without an extension" in bare.cause


def test_within_size() -> None:
    ctx = _ctx(max_bytes=10)
    assert push_rules.within_size(_item("knowledge/a.md", size=10), ctx, _state(ctx)) is None
    refused = push_rules.within_size(_item("knowledge/a.md", size=11), ctx, _state(ctx))
    assert refused is not None and refused.code == "too_large" and "11 bytes" in refused.cause


@pytest.mark.parametrize(
    ("current", "base", "fix"),
    [
        (CurrentFile(3, SHA), 2, "Pull it, merge, and push again."),
        (CurrentFile(3, SHA), None, "Pull it, merge, and push with base_version 3."),
        (CurrentFile(3, None), 3, "Pull, then push it as a new file (no base)."),
        (None, 1, "Pull, then push it as a new file (no base)."),
    ],
)
def test_not_stale(current: CurrentFile | None, base: int | None, fix: str) -> None:
    ctx = _ctx(current={"knowledge/a.md": current} if current else {})
    refused = push_rules.not_stale(_item("knowledge/a.md", base=base), ctx, _state(ctx))
    assert refused is not None and refused.code == "stale_base" and refused.fix == fix
    ok = _ctx(current={"knowledge/a.md": CurrentFile(3, SHA)})
    assert push_rules.not_stale(_item("knowledge/a.md", base=3), ok, _state(ok)) is None


def test_new_folder_limit() -> None:
    ctx = _ctx()
    state = _state(ctx)
    state.new_folders = [FolderRule(f"f{i}") for i in range(MAX_NEW_FOLDERS)]
    assert push_rules.new_folder_limit(ctx, state) is None
    state.new_folders.append(FolderRule("one-more"))
    refused = push_rules.new_folder_limit(ctx, state)
    assert refused is not None and refused.code == "too_many_new_folders" and "201 folders" in refused.cause


# ---- whole pushes ------------------------------------------------------------------------------------------------


def test_add_update_unchanged() -> None:
    current = {"knowledge/a.md": CurrentFile(2, SHA), "knowledge/b.md": CurrentFile(1, "b" * 64)}
    plan = plan_push(
        [_item("knowledge/a.md", base=2), _item("knowledge/b.md", "c" * 64, base=1), _item("knowledge/c.md", "d" * 64)],
        _ctx(current=current),
    )
    assert [(f.action, f.version) for f in plan.files] == [("unchanged", 2), ("update", 2), ("add", 1)]
    assert not plan.problems and plan.new_folders == []


def test_a_push_creates_its_folders_parents_first_with_inherited_types_once() -> None:
    plan = plan_push(
        [_item("Logs/FITS-782/notes.md"), _item("Logs/FITS-782/captures/c.zip"), _item("Logs/FITS-782/b.log")], _ctx()
    )
    assert not plan.problems
    assert plan.new_folder_paths == ["Logs/FITS-782", "Logs/FITS-782/captures"]
    assert all(f.allowed_extensions == (".log", ".md", ".zip") for f in plan.new_folders)
    assert [f.folder_path for f in plan.files] == ["Logs/FITS-782", "Logs/FITS-782/captures", "Logs/FITS-782"]


def test_owner_and_member_create_folders_when_the_setting_is_on() -> None:
    for role in (Role.OWNER, Role.MEMBER):
        assert plan_push([_item("tmp/x/a.md")], _ctx(role=role)).new_folder_paths == ["tmp", "tmp/x"]


def test_setting_off_refuses_new_folders_for_everyone() -> None:
    for role in (Role.OWNER, Role.MEMBER):
        plan = plan_push([_item("tmp/a.md"), _item("knowledge/ok.md")], _ctx(creates=False, role=role))
        assert [p.code for p in plan.problems] == ["outside_structure"] and plan.new_folders == []


def test_misspelt_folder_with_the_setting_off_is_a_case_clash() -> None:
    plan = plan_push([_item("logs/a.log")], _ctx(creates=False))
    (problem,) = plan.problems
    assert problem.code == "name_case_clash" and problem.fix == "Use Logs/a.log."


def test_every_problem_is_listed_and_only_the_first_per_item() -> None:
    items = [
        _item("results/x.xlsx", size=1000),  # outside nothing (created), but too large: one problem only
        _item("knowledge/r.log"),
        _item("Logs/a.log"),
        _item("Logs/a.log"),
        _item("logs/b.log"),
    ]
    assert _codes(items) == ["too_large", "type_not_allowed", "listed_twice", "name_case_clash"]


def test_file_and_folder_clashes() -> None:
    assert _codes([_item("knowledge")]) == ["name_kind_clash"]  # a file where a folder is
    assert _codes([_item("notes/a.md")], _ctx(live={"notes": "notes"})) == [
        "name_kind_clash"
    ]  # a folder where a file is
    assert _codes([_item("A/x.md"), _item("a/y.md")]) == ["name_case_clash"]  # two spellings in one push
    assert _codes([_item("New/a.md"), _item("New")]) == ["name_kind_clash"]
    assert _codes([_item("Notes"), _item("notes/a.md")]) == ["name_kind_clash"]


def test_a_deleted_file_frees_its_name_and_continues_its_versions() -> None:
    # The lookup answers live files only, so a tombstone is not in `live`; its own path may be pushed again.
    folder = plan_push([_item("old/a.md")], _ctx(current={"old": CurrentFile(4, None)}))
    assert not folder.problems and folder.new_folder_paths == ["old"]
    again = plan_push([_item("knowledge/gone.md")], _ctx(current={"knowledge/gone.md": CurrentFile(2, None)}))
    assert [(f.action, f.version) for f in again.files] == [("add", 3)]


def test_too_many_new_folders_refuses_the_push() -> None:
    items = [_item(f"f{i}/a.md") for i in range(MAX_NEW_FOLDERS + 1)]
    plan = plan_push(items, _ctx())
    assert [p.code for p in plan.problems] == ["too_many_new_folders"]


def test_only_stale() -> None:
    plan = plan_push([_item("knowledge/a.md", base=1)], _ctx(current={"knowledge/a.md": CurrentFile(2, SHA)}))
    assert plan.only_stale
    assert not plan_push([_item("tmp/a.md")], _ctx(creates=False)).only_stale


def test_refusal_cause_counts_paths() -> None:
    one = plan_push([_item("knowledge/r.log"), _item("knowledge/ok.md")], _ctx())
    assert one.refusal_cause() == "1 of 2 paths has a problem; nothing was stored."
    two = plan_push([_item("knowledge/r.log"), _item("knowledge/s.log"), _item("Logs/a.log")], _ctx())
    assert two.refusal_cause() == "2 of 3 paths have a problem; nothing was stored."
    whole = plan_push([_item(f"f{i}/a.md") for i in range(MAX_NEW_FOLDERS + 1)], _ctx())
    assert whole.refusal_cause() == "The push as a whole has a problem; nothing was stored."
