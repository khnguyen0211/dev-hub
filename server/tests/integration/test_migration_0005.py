# ruff: noqa: S608, E501  (rows built from the test's own uuids, one statement per line)
"""Migration 0005 (plan 005 D3) and `names check` (D5.5) on data stored at 0004.

Upgrade backfills name keys and kinds and turns pushes-create-folders on; a clash of letter case, or of a folder and
a live file, stops it with the list and leaves the schema at 0004. `names check` lists the same clashes at 0004.
"""

import os
import subprocess
import sys
import uuid

import pytest

from tests.integration.conftest import SERVER, TEST_DB
from tests.integration.migration_support import alembic, sql


def _names_check(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DEVHUB_DATABASE_URL": TEST_DB}
    return subprocess.run(  # noqa: S603  (fixed arguments)
        [sys.executable, "-m", "app.cli", "names", "check", *args], cwd=SERVER, env=env, capture_output=True, text=True
    )


class Data:
    """A workspace, a user and project `name` at schema 0004, with helpers that add rows."""

    def __init__(self, name: str = "sample-project") -> None:
        self.ws, self.user, self.project, self.root = (uuid.uuid4() for _ in range(4))
        self.name = name
        self.rows = [
            f"insert into workspaces (id, name) values ('{self.ws}', 'w')",
            f"insert into users (id, workspace_id, email, display_name, password_hash) values ('{self.user}', '{self.ws}', '{uuid.uuid4().hex}@example.com', 'An Tran', 'x')",
            f"insert into projects (id, workspace_id, name, created_by) values ('{self.project}', '{self.ws}', '{name}', 'An Tran')",
            f"insert into folders (id, project_id, path, created_by) values ('{self.root}', '{self.project}', '', 'An Tran')",
        ]
        self.revision = uuid.uuid4()
        self.rows.append(
            f"insert into revisions (id, project_id, number, message, actor_label) values ('{self.revision}', '{self.project}', 1, 'm', 'An Tran')"
        )

    def folder(self, path: str) -> uuid.UUID:
        folder = uuid.uuid4()
        self.rows.append(
            f"insert into folders (id, project_id, path, created_by) values ('{folder}', '{self.project}', '{path}', 'An Tran')"
        )
        return folder

    def file(self, path: str, version: int = 1, text: str | None = None, deleted: bool = False) -> None:
        sha = "null" if deleted else f"'{'a' * 64}'"
        content = "null" if text is None else f"'{text}'"
        self.rows.append(
            f"insert into file_versions (id, project_id, path, folder_id, version, revision_id, revision_number, sha256, size, content_type, text_content) "
            f"values ('{uuid.uuid4()}', '{self.project}', '{path}', '{self.root}', {version}, '{self.revision}', 1, {sha}, 1, 'x', {content})"
        )


async def _at_0004(*data: Data) -> None:
    assert alembic("downgrade", "0004").returncode == 0
    await sql(*[row for d in data for row in d.rows])


async def test_upgrade_backfills_keys_kinds_and_the_setting() -> None:
    data = Data()
    data.folder("Logs")
    data.folder("Logs/FITS-782")
    data.file("Logs/FITS-782/Notes.MD", text="# notes")
    data.file("Logs/FITS-782/capture.zip")
    data.file("Logs/big.log")  # too large for text_content: a text name
    data.file("Logs/tool.exe")
    data.file("Docs", deleted=True)  # a tombstone frees its name
    data.folder("docs")
    build, run = uuid.uuid4(), uuid.uuid4()
    data.rows += [
        f"insert into builds (id, project_id, version, notes, actor_label) values ('{build}', '{data.project}', '1.0', '', 'An Tran')",
        *(
            f"insert into build_files (id, build_id, name, sha256, size, content_type) values ('{uuid.uuid4()}', '{build}', '{n}', '{'b' * 64}', 1, 'x')"
            for n in ("Setup.exe", "release-notes.md", "symbols.7z")
        ),
        f"insert into runs (id, project_id, number, name, status, summary, environment, error_count, actor_label) values ('{run}', '{data.project}', 1, 'r', 'pass', '', '{{}}', 0, 'An Tran')",
        *(
            f"insert into run_files (id, run_id, name, sha256, size, content_type, is_text, error_count) values ('{uuid.uuid4()}', '{run}', '{n}', '{'c' * 64}', 1, 'x', {t}, 0)"
            for n, t in (("bench.log", "true"), ("dump.bin", "false"), ("logs.zip", "false"), ("utf16.log", "false"))
        ),
    ]
    await _at_0004(data)
    upgraded = alembic("upgrade", "head")
    assert upgraded.returncode == 0, upgraded.stderr[-2000:]
    setting, folders, files, builds, runs = await sql(
        "select push_creates_folders from projects",
        "select path, path_key, created_revision from folders order by path",
        "select path, path_key, kind from file_versions order by path",
        "select name, kind, line_count from build_files order by name",
        "select name, kind from run_files order by name",
    )
    assert setting == [(True,)]
    assert folders == [
        ("", "", None),
        ("Logs", "logs", None),
        ("Logs/FITS-782", "logs/fits-782", None),
        ("docs", "docs", None),
    ]
    assert files == [
        ("Docs", "docs", "binary"),
        ("Logs/FITS-782/Notes.MD", "logs/fits-782/notes.md", "text"),
        ("Logs/FITS-782/capture.zip", "logs/fits-782/capture.zip", "archive"),
        ("Logs/big.log", "logs/big.log", "text"),
        ("Logs/tool.exe", "logs/tool.exe", "binary"),
    ]
    assert builds == [
        ("Setup.exe", "binary", None),
        ("release-notes.md", "text", None),
        ("symbols.7z", "archive", None),
    ]
    assert runs == [("bench.log", "text"), ("dump.bin", "binary"), ("logs.zip", "archive"), ("utf16.log", "binary")]


async def test_the_new_constraints_hold() -> None:
    data = Data()
    await _at_0004(data)
    assert alembic("upgrade", "head").returncode == 0
    with pytest.raises(Exception, match="uq_folders_project_id_path_key"):
        await sql(
            f"insert into folders (id, project_id, path, path_key, created_by) values ('{uuid.uuid4()}', '{data.project}', 'LOGS', '', 'x')"
        )
    build = uuid.uuid4()
    await sql(
        f"insert into builds (id, project_id, version, notes, actor_label) values ('{build}', '{data.project}', '2', '', 'x')"
    )
    with pytest.raises(Exception, match="ck_build_files_kind"):
        await sql(
            f"insert into build_files (id, build_id, name, sha256, size, content_type, kind) "
            f"values ('{uuid.uuid4()}', '{build}', 'a', '{'d' * 64}', 1, 'x', 'image')"
        )


@pytest.mark.parametrize(
    ("first", "second", "listed"),
    [
        (("folder", "Logs"), ("folder", "logs"), "sample-project: Logs/ (folder) vs logs/ (folder)"),
        (("file", "Notes.md"), ("file", "notes.MD"), "sample-project: Notes.md (file) vs notes.MD (file)"),
        (("folder", "Logs/run"), ("file", "logs/RUN"), "sample-project: Logs/run/ (folder) vs logs/RUN (file)"),
    ],
    ids=["two folder spellings", "two file spellings", "a folder and a file"],
)
async def test_a_clash_stops_the_upgrade_and_names_check_lists_it(
    first: tuple[str, str], second: tuple[str, str], listed: str
) -> None:
    data = Data()
    for kind, path in (first, second):
        if kind == "folder":
            data.folder(path)
        else:
            data.file(path)
    await _at_0004(data)
    checked = _names_check()
    assert checked.returncode == 1 and listed in checked.stdout, checked.stdout + checked.stderr
    assert "1 name(s) clash" in checked.stdout
    refused = alembic("upgrade", "head")
    assert refused.returncode != 0
    assert listed in refused.stderr and "Nothing was changed" in refused.stderr
    version, columns = await sql(
        "select version_num from alembic_version",
        "select count(*) from information_schema.columns where table_name = 'projects' and column_name = 'push_creates_folders'",
    )
    assert version == [("0004",)] and columns == [(0,)]
    await sql(f"delete from projects where id = '{data.project}'")  # let the fixture upgrade again


async def test_names_check_passes_clean_data_and_filters_by_project() -> None:
    clean, clashing = Data("clean-project"), Data("clashing-project")
    clean.folder("Logs")
    clean.file("Logs/a.md")
    clashing.folder("A")
    clashing.folder("a")
    await _at_0004(clean, clashing)
    only_clean = _names_check("--project", "clean-project")
    assert only_clean.returncode == 0 and "no names clash (letter case, folder and file)" in only_clean.stdout
    everything = _names_check()
    assert everything.returncode == 1 and "clashing-project: A/ (folder) vs a/ (folder)" in everything.stdout
    await sql(f"delete from projects where id = '{clashing.project}'")
    assert alembic("upgrade", "head").returncode == 0
    after = _names_check()  # it also runs against the schema after 0005
    assert after.returncode == 0, after.stdout + after.stderr


async def test_downgrade_removes_what_upgrade_added() -> None:
    assert alembic("downgrade", "0004").returncode == 0
    (columns,) = await sql(
        "select count(*) from information_schema.columns where (table_name, column_name) in "
        "(('projects', 'push_creates_folders'), ('folders', 'path_key'), ('folders', 'created_revision'), "
        "('file_versions', 'path_key'), ('file_versions', 'kind'), ('build_files', 'kind'), ('build_files', 'line_count'), "
        "('run_files', 'kind'))"
    )
    assert columns == [(0,)]


@pytest.fixture(autouse=True)
def _at_head() -> None:  # type: ignore[misc]
    """Every test leaves the database at the newest revision for the next test file."""
    yield
    done = alembic("upgrade", "head")
    assert done.returncode == 0, done.stderr[-2000:]
