"""Integration fixtures: a real Postgres (deploy/compose.test.yaml), migrations once, tables emptied per test.

DEVHUB_TEST_DATABASE_URL overrides the default test database URL.
"""

import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.infra.models_registry import metadata
from app.main import build_context, create_app

SERVER = Path(__file__).resolve().parents[2]
TEST_DB = os.environ.get(
    "DEVHUB_TEST_DATABASE_URL", "postgresql+asyncpg://devhub:devhub-test-only@127.0.0.1:55432/devhub_test"
)
OWNER_EMAIL = "owner@example.com"
OWNER_PASSWORD = "correct-horse-battery-staple"


@pytest.fixture(scope="session", autouse=True)
def migrated() -> None:
    env = {**os.environ, "DEVHUB_DATABASE_URL": TEST_DB, "DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES": "1",
           "DEVHUB_DOWNGRADE_DROPS_DEVICES": "1"}
    for args in (["downgrade", "base"], ["upgrade", "head"]):
        done = subprocess.run(  # noqa: S603  (fixed alembic arguments)
            [sys.executable, "-m", "alembic", *args], cwd=SERVER, env=env, capture_output=True, text=True
        )
        if done.returncode != 0:
            pytest.exit(
                f"alembic {args[0]} failed (is the test database up? "
                f"docker compose -f deploy/compose.test.yaml up -d --wait):\n{done.stderr[-2000:]}"
            )


@pytest.fixture(autouse=True)
async def clean_tables() -> AsyncIterator[None]:
    engine = create_async_engine(TEST_DB)
    names = ", ".join(t.name for t in reversed(metadata.sorted_tables))
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    await engine.dispose()
    yield


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=TEST_DB,
        data_dir=tmp_path,
        public_url="http://test",
        log_level="WARNING",
        max_file_bytes=1024 * 1024,
        text_max_bytes=64 * 1024,
    )


@pytest.fixture
async def app(settings: Settings):  # type: ignore[no-untyped-def]
    # The lifespan (MCP session manager) is entered inside MCP tests: an async-generator fixture would open
    # its task group in one task and close it in another.
    application = create_app(build_context(settings))
    yield application
    await application.state.ctx.db.dispose()


class Hub:
    """Test helper: an owner session and machine clients against one app."""

    def __init__(self, app) -> None:  # type: ignore[no-untyped-def]
        self.app = app
        self.transport = httpx.ASGITransport(app=app)

    def client(self, token: str | None = None) -> httpx.AsyncClient:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return httpx.AsyncClient(transport=self.transport, base_url="http://test", headers=headers)

    async def owner(self) -> httpx.AsyncClient:
        from app.services import Services

        ctx = self.app.state.ctx
        async with ctx.db.sessions() as session:
            await Services(ctx, session).identity.create_owner(OWNER_EMAIL, OWNER_PASSWORD, "Owner")
        client = self.client()
        client.headers["X-DevHub-Request"] = "1"
        response = await client.post("/api/v1/auth/login", json={"email": OWNER_EMAIL, "password": OWNER_PASSWORD})
        assert response.status_code == 200, response.text
        return client

    async def machine(
        self, owner: httpx.AsyncClient, name: str, role: str = "member"
    ) -> tuple[httpx.AsyncClient, str, str]:
        response = await owner.post("/api/v1/machines", json={"name": name, "workspace_role": role})
        assert response.status_code == 201, response.text
        body = response.json()
        return self.client(body["token"]), body["token"], body["machine"]["id"]


@pytest.fixture
def hub(app) -> Hub:  # type: ignore[no-untyped-def]
    return Hub(app)


def key() -> str:
    return uuid.uuid4().hex


# Remote storage fixtures (plan 002); imported here so every integration test can ask for them by name.
from tests.integration.storage_support import bucket, remote_hub, s3_endpoint, switch, switch_hub  # noqa: E402, F401
