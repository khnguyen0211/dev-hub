"""Rules of the files of one build or run (plan 005 D5.3; pure, check R5).

A rule takes the file names of one call and the record's policy and answers its problems. `RECORD_RULES` runs in
order; `check_record_files` collects every problem, so one refusal lists all of them. A new rule (say, allowed types
per project) is a function here, its entry in `RECORD_RULES` and its test (`test_record_rules.py` asserts that every
rule is covered, R4).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from app.modules.records.problems import RECORDS
from app.shared.errors import InvalidInput
from app.shared.names import name_key
from app.shared.problems import COMMON, Problem

if TYPE_CHECKING:
    from app.config import Settings

BUILD_MAX_FILES = 20
RUN_MAX_FILES = 100
PLAIN_NAME = re.compile(r"^[^\x00-\x1f/\\:*?\"<>|]{1,200}$")
SEPARATOR_REMEDY = "Pass the files themselves, or zip the folder and pass the .zip."
RENAME_REMEDY = "Rename the file to a plain name, such as setup.exe or service.log."


@dataclass(frozen=True, slots=True)
class RecordPolicy:
    record: str  # "build" | "run": the word in messages
    min_files: int  # build 1; run 0 (a run may hold no file: MCP push_run's logs are optional since 0.1.0, tasks I24)
    max_files: int
    max_file_bytes: int
    count_errors: bool  # error lines are counted for runs only
    pull_command: str  # with {key}: the CLI command that downloads the record


def build_policy(settings: "Settings") -> RecordPolicy:
    return RecordPolicy("build", 1, BUILD_MAX_FILES, settings.max_build_file_bytes, False, "devhub pull-build {key}")


def run_policy(settings: "Settings") -> RecordPolicy:
    return RecordPolicy("run", 0, RUN_MAX_FILES, settings.max_run_file_bytes, True, "devhub pull-run {key}")


RecordRule = Callable[[list[str], RecordPolicy], list[Problem]]


def has_files(names: list[str], policy: RecordPolicy) -> list[Problem]:
    return [RECORDS.problem("no_files", record=policy.record)] if len(names) < policy.min_files else []


def within_count(names: list[str], policy: RecordPolicy) -> list[Problem]:
    if len(names) <= policy.max_files:
        return []
    return [RECORDS.problem("too_many_files", record=policy.record, limit=policy.max_files, count=len(names))]


def _name_reason(name: str) -> str | None:
    if "/" in name or "\\" in name:
        return "it has a folder separator; a build or a run takes files, never folders"
    if not name or len(name) > 200:
        return "it is empty or longer than 200 characters"
    if not PLAIN_NAME.match(name):
        return 'it has a character that file names may not hold (control characters or : * ? " < > |)'
    if name in (".", ".."):
        return "it is . or .."
    if name != name.strip():
        return "it starts or ends with a space"
    return None


def plain_names(names: list[str], policy: RecordPolicy) -> list[Problem]:
    found = []
    for name in names:
        if (reason := _name_reason(name)) is not None:
            remedy = SEPARATOR_REMEDY if "separator" in reason else RENAME_REMEDY
            found.append(COMMON.problem("invalid_name", name, name=repr(name), reason=reason, remedy=remedy))
    return found


def _other_name(name: str) -> str:
    path = PurePosixPath(name)
    return f"{path.stem}-2{path.suffix}" if path.suffix else f"{name}-2"


def no_case_clash(names: list[str], policy: RecordPolicy) -> list[Problem]:
    """Two names with one key: the same name twice (`listed_twice`) or two spellings (`name_case_clash`). Names that
    are not plain are left to `plain_names` (one problem per name, and no control character in these texts)."""
    first: dict[str, str] = {}
    found = []
    for name in names:
        if _name_reason(name) is not None:
            continue
        key = name_key(name)
        if key not in first:
            first[key] = name
            continue
        existing = first[key]
        if existing == name:
            found.append(COMMON.problem("listed_twice", name, name=name, call=policy.record, item="file"))
        else:
            suggestion = f"one spelling for both, or another name such as {_other_name(name)}"
            found.append(COMMON.problem("name_case_clash", name, name=name, existing=existing, suggestion=suggestion))
    return found


RECORD_RULES: tuple[RecordRule, ...] = (has_files, within_count, plain_names, no_case_clash)


def check_record_files(names: list[str], policy: RecordPolicy) -> list[Problem]:
    """Every problem of the names, in rule order (empty when the files may be stored)."""
    return [problem for rule in RECORD_RULES for problem in rule(names, policy)]


def refusal(problems: list[Problem], count: int, policy: RecordPolicy) -> InvalidInput:
    """The refusal of a call whose files have problems: one problem stands alone, several are counted."""
    if len(problems) == 1:
        return InvalidInput.of(problems[0])
    named = len({p.subject for p in problems if p.subject})
    cause = (
        f"{named} of the {count} files of this {policy.record} have a problem; nothing was stored."
        if named == len(problems)
        else f"The files of this {policy.record} have {len(problems)} problems; nothing was stored."
    )
    return InvalidInput(
        cause, fix="Fix each file as its own fix says, then send the same call again.", problems=problems
    )


def not_readable(name: str, kind: str, policy: RecordPolicy, key: str) -> InvalidInput:
    """Reading lines of an archive or a binary file: the cause says what it is, the fix how to get it."""
    article = "an" if kind[:1] in "aeiou" else "a"
    command = policy.pull_command.format(key=key)
    problem = RECORDS.problem("not_readable", name, name=name, article=article, kind=kind, pull_command=command)
    return InvalidInput.of(problem)
