"""Rules of the files of a build or a run (plan 005 D5.3, R4: every rule of RECORD_RULES is covered here)."""

import pytest

from app.config import Settings
from app.modules.records.domain import (
    BUILD_MAX_FILES,
    RECORD_RULES,
    RUN_MAX_FILES,
    RecordPolicy,
    build_policy,
    check_record_files,
    not_readable,
    refusal,
    run_policy,
)

SETTINGS = Settings(database_url="postgresql+asyncpg://x/y")
BUILD = build_policy(SETTINGS)
RUN = run_policy(SETTINGS)
COVERED = {"has_files", "within_count", "plain_names", "no_case_clash"}


def codes(names: list[str], policy: RecordPolicy) -> list[tuple[str, str]]:
    return [(p.code, p.subject) for p in check_record_files(names, policy)]


def test_every_rule_is_covered_in_order() -> None:
    assert [r.__name__ for r in RECORD_RULES] == ["has_files", "within_count", "plain_names", "no_case_clash"]
    assert {r.__name__ for r in RECORD_RULES} == COVERED


def test_policies() -> None:
    assert (BUILD.record, BUILD.min_files, BUILD.max_files, BUILD.count_errors) == ("build", 1, BUILD_MAX_FILES, False)
    assert (RUN.record, RUN.min_files, RUN.max_files, RUN.count_errors) == ("run", 0, RUN_MAX_FILES, True)
    assert (BUILD_MAX_FILES, RUN_MAX_FILES) == (20, 100)
    assert BUILD.max_file_bytes == SETTINGS.max_build_file_bytes and RUN.max_file_bytes == SETTINGS.max_run_file_bytes


def test_has_files_a_build_needs_one_a_run_may_have_none() -> None:
    assert codes([], BUILD) == [("no_files", "")]
    assert codes([], RUN) == []


@pytest.mark.parametrize(("policy", "limit"), [(BUILD, 20), (RUN, 100)])
def test_within_count(policy: RecordPolicy, limit: int) -> None:
    assert codes([f"f{i}.log" for i in range(limit)], policy) == []
    found = check_record_files([f"f{i}.log" for i in range(limit + 1)], policy)
    assert [p.code for p in found] == ["too_many_files"]
    assert f"at most {limit} files; {limit + 1} were given" in found[0].cause


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("Release/Setup.exe", "folder separator"),
        ("logs\\a.log", "folder separator"),
        ("a:b.log", "character"),
        ("a\x01.log", "character"),
        ("..", ". or .."),
        (" a.log", "space"),
        ("x" * 201, "longer than 200"),
    ],
)
def test_plain_names(name: str, reason: str) -> None:
    found = check_record_files([name], RUN)
    assert [(p.code, p.subject) for p in found] == [("invalid_name", name)]
    assert reason in found[0].cause
    remedy = "zip the folder" if reason == "folder separator" else "Rename the file"
    assert remedy in found[0].fix


def test_plain_names_accept_ordinary_files() -> None:
    assert codes(["Setup.exe", "release notes.md", "symbols.zip", "a.b.c-1.log"], BUILD) == []


def test_no_case_clash_names_both_spellings_and_a_name_listed_twice() -> None:
    found = check_record_files(["Service.log", "service.log", "env.json", "env.json"], RUN)
    assert [(p.code, p.subject) for p in found] == [("name_case_clash", "service.log"), ("listed_twice", "env.json")]
    assert "differs only in letter case from Service.log" in found[0].cause
    assert "service-2.log" in found[0].fix
    assert (found[1].cause, found[1].fix) == ("env.json is listed twice in the same run.", "List each file once.")


def test_a_name_that_is_not_plain_gets_one_problem_only() -> None:
    bad = "logs/a.log"  # listed twice, but only its invalid name is reported, once per listing
    names = [bad, bad, "A\x01.log", "a\x01.log"]
    assert codes(names, RUN) == [("invalid_name", name) for name in names]


def test_every_problem_is_listed() -> None:
    names = ["a/b.log", "A.log", "a.log"] + [f"f{i}" for i in range(19)]
    assert [c for c, _ in codes(names, BUILD)] == ["too_many_files", "invalid_name", "name_case_clash"]


def test_refusal_one_problem_stands_alone_several_are_counted() -> None:
    one = refusal(check_record_files([], BUILD), 0, BUILD)
    assert (one.code, one.cause) == ("invalid_input", "A build needs at least one file.")
    several = refusal(check_record_files(["a/b.log", "A.log", "a.log"], RUN), 3, RUN)
    assert several.cause == "2 of the 3 files of this run have a problem; nothing was stored."
    assert len(several.problems) == 2 and several.fix.startswith("Fix each file")
    mixed = refusal(check_record_files(["a/b"] + [f"f{i}" for i in range(20)], BUILD), 21, BUILD)
    assert mixed.cause == "The files of this build have 2 problems; nothing was stored."


def test_not_readable_names_the_kind_and_the_pull_command() -> None:
    error = not_readable("abcd.zip", "archive", RUN, "12")
    assert error.cause == "abcd.zip is an archive file; dev-hub reads text files only and never opens archives."
    assert error.fix == "Download it with `devhub pull-run 12` and open it on your computer."
    assert [p.code for p in error.problems] == ["not_readable"]
    assert "a binary file" in not_readable("Setup.exe", "binary", BUILD, "1.4.3").cause
    assert "`devhub pull-build 1.4.3`" in not_readable("Setup.exe", "binary", BUILD, "1.4.3").fix
