# ruff: noqa: S608, E501  (rows built from the test's own uuids, one statement per line)
"""Migration 0004 on a database holding plan 001 data (plan 003 T4, tech design D3, requirements §9.3).

Upgrade keeps projects, revisions and runs with their labels, makes every user admin and owner of every project of
the workspace, and drops machines, their tokens and pulls. Downgrade refuses while device grants exist.
"""

import os
import subprocess
import sys
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.integration.conftest import SERVER, TEST_DB


def _alembic(*args: str, drops_data: bool = True) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DEVHUB_DATABASE_URL": TEST_DB, "DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES": "1"}
    if drops_data:
        env["DEVHUB_DOWNGRADE_DROPS_DATA"] = "1"
    else:
        env.pop("DEVHUB_DOWNGRADE_DROPS_DATA", None)
    return subprocess.run(  # noqa: S603  (fixed alembic arguments)
        [sys.executable, "-m", "alembic", *args], cwd=SERVER, env=env, capture_output=True, text=True
    )


async def _sql(*statements: str) -> list[list[tuple]]:
    engine = create_async_engine(TEST_DB)
    results = []
    async with engine.begin() as conn:
        for statement in statements:
            result = await conn.execute(text(statement))
            results.append(list(result.all()) if result.returns_rows else [])
    await engine.dispose()
    return results


async def test_upgrade_keeps_data_and_makes_users_owners() -> None:
    ws, user, machine, project, revision, run = (uuid.uuid4() for _ in range(6))
    try:
        assert _alembic("downgrade", "0003").returncode == 0
        await _sql(
            f"insert into workspaces (id, name) values ('{ws}', 'w')",
            f"insert into users (id, workspace_id, email, display_name, password_hash) "
            f"values ('{user}', '{ws}', 'an@example.com', 'An Tran', 'x')",
            f"insert into machines (id, workspace_id, name, workspace_role) values ('{machine}', '{ws}', 'test-pc', 'member')",
            f"insert into machine_tokens (id, machine_id, prefix, token_hash) values ('{uuid.uuid4()}', '{machine}', 'p', 'h')",
            f"insert into projects (id, workspace_id, name, created_by) values ('{project}', '{ws}', 'sample-project', 'An Tran')",
            f"insert into project_members (project_id, machine_id, role) values ('{project}', '{machine}', 'member')",
            f"insert into revisions (id, project_id, number, message, actor_label, machine_id) "
            f"values ('{revision}', '{project}', 1, 'first', 'test-pc', '{machine}')",
            f"insert into runs (id, project_id, number, name, status, summary, environment, error_count, actor_label, "
            f"machine_id) values ('{run}', '{project}', 1, 'smoke', 'pass', '', '{{}}', 0, 'test-pc', '{machine}')",
            f"insert into run_pulls (run_id, machine_id) values ('{run}', '{machine}')",
            f"insert into activity (workspace_id, project_id, actor_label, machine_id, action, kind, summary, outcome) "
            f"values ('{ws}', '{project}', 'test-pc', '{machine}', 'create_machine', 'machine', 's', 'ok')",
        )
        upgraded = _alembic("upgrade", "head")
        assert upgraded.returncode == 0, upgraded.stderr[-2000:]
        members, admin, labels, pulls, kinds, tables = await _sql(
            "select user_id, role from project_members",
            f"select is_admin from users where id = '{user}'",
            "select (select actor_label from revisions), (select actor_label from runs)",
            "select count(*) from run_pulls",
            "select kind from activity",
            "select count(*) from information_schema.tables where table_name in ('machines', 'machine_tokens')",
        )
        assert members == [(user, "owner")]
        assert admin == [(True,)]
        assert labels == [("test-pc", "test-pc")]
        assert pulls == [(0,)]
        assert kinds == [("device",)]
        assert tables == [(0,)]
    finally:
        assert _alembic("upgrade", "head").returncode == 0


async def test_downgrade_refuses_while_devices_are_connected() -> None:
    ws, user, device = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    await _sql(
        f"insert into workspaces (id, name) values ('{ws}', 'w')",
        f"insert into users (id, workspace_id, email, display_name, password_hash) "
        f"values ('{user}', '{ws}', 'an@example.com', 'An Tran', 'x')",
        f"insert into devices (id, user_id, name) values ('{device}', '{user}', 'dev-pc')",
        "insert into oauth_clients (client_id, client_name, redirect_uris, metadata) "
        "values ('c1', 'Claude Code', '{http://127.0.0.1/cb}', '{}')",
        f"insert into oauth_grants (id, device_id, client_id, client_name) "
        f"values ('{uuid.uuid4()}', '{device}', 'c1', 'Claude Code')",
    )
    refused = _alembic("downgrade", "0003", drops_data=False)
    assert refused.returncode != 0
    assert "devices" in refused.stderr and "would be lost" in refused.stderr
    (version,) = await _sql("select version_num from alembic_version")
    assert version == [("0004",)]


@pytest.mark.parametrize("kept", ["invitation", "role"])
async def test_downgrade_refuses_while_roles_or_invitations_exist(kept: str) -> None:
    """Without any device, a pending invitation or a user's role in a project would still be lost (review, T15)."""
    ws, user, project = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    rows = [
        f"insert into workspaces (id, name) values ('{ws}', 'w')",
        f"insert into users (id, workspace_id, email, display_name, password_hash) "
        f"values ('{user}', '{ws}', 'an-{kept}@example.com', 'An Tran', 'x')",
        f"insert into projects (id, workspace_id, name, created_by) values ('{project}', '{ws}', 'p-{kept}', 'An Tran')",
    ]
    if kept == "invitation":
        rows.append(
            f"insert into invitations (id, project_id, email, role, invited_by_name, token_hash, state, link_created_at, "
            f"expires_at) values ('{uuid.uuid4()}', '{project}', 'chi@example.com', 'member', 'An Tran', "
            f"'{uuid.uuid4().hex * 2}', 'pending', now(), now() + interval '7 days')"
        )
    else:
        rows.append(f"insert into project_members (project_id, user_id, role) values ('{project}', '{user}', 'owner')")
    await _sql(*rows)
    refused = _alembic("downgrade", "0003", drops_data=False)
    assert refused.returncode != 0
    assert "would be lost" in refused.stderr
    (version,) = await _sql("select version_num from alembic_version")
    assert version == [("0004",)]


@pytest.fixture(autouse=True)
def _at_head() -> None:
    """Every test of this file leaves the database at the newest revision for the next test file."""
    yield
    assert _alembic("upgrade", "head").returncode == 0
