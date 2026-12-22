"""Integration fixtures: a real Postgres (deploy/compose.test.yaml), migrations once, tables emptied per test.

DEVHUB_TEST_DATABASE_URL overrides the default test database URL; a database that does not exist is created
(scripts/checks/integration_shards.py gives each shard its own).
"""

import asyncio
import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.infra.models_registry import metadata
from app.main import build_context, create_app
from app.services import open_services
from tests.integration.mail_support import ResendStub
from tests.integration.support_auth import device_token

SERVER = Path(__file__).resolve().parents[2]
TEST_DB = os.environ.get(
    "DEVHUB_TEST_DATABASE_URL", "postgresql+asyncpg://devhub:devhub-test-only@127.0.0.1:55432/devhub_test"
)
ADMIN_EMAIL = "an@example.com"
PASSWORD = "correct-horse-battery-staple"


async def _create_missing_database() -> None:
    wanted = make_url(TEST_DB)
    engine = create_async_engine(wanted.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        if not await conn.scalar(text("select 1 from pg_database where datname = :name"), {"name": wanted.database}):
            await conn.execute(text(f'create database "{wanted.database}"'))
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated() -> None:
    try:
        asyncio.run(_create_missing_database())
    except OSError as exc:
        pytest.exit(
            f"no test database at {make_url(TEST_DB).host} ({exc}): "
            "docker compose -f deploy/compose.test.yaml up -d --wait"
        )
    env = {
        **os.environ,
        "DEVHUB_DATABASE_URL": TEST_DB,
        "DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES": "1",
        "DEVHUB_DOWNGRADE_DROPS_DATA": "1",
    }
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
        public_url="http://localhost",  # the OAuth issuer must be https or loopback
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
    """Test helper: web sessions and connected devices of sample users against one app (support_auth.py)."""

    def __init__(self, app) -> None:  # type: ignore[no-untyped-def]
        self.app = app
        self.transport = httpx.ASGITransport(app=app)

    def client(self, token: str | None = None) -> httpx.AsyncClient:
        """A device's client (bearer token), or a browser: its changes carry the CSRF header."""
        headers = {"Authorization": f"Bearer {token}"} if token else {"X-DevHub-Request": "1"}
        return httpx.AsyncClient(transport=self.transport, base_url="http://localhost", headers=headers)

    async def admin(self) -> httpx.AsyncClient:
        """An Tran, made by `create-owner`, signed in on the web."""
        async with open_services(self.app.state.ctx) as services:
            await services.users.create_admin(ADMIN_EMAIL, PASSWORD, "An Tran")
        return await self.sign_in(ADMIN_EMAIL)

    async def sign_in(self, email: str) -> httpx.AsyncClient:
        client = self.client()
        response = await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return client

    async def user(self, email: str, name: str) -> httpx.AsyncClient:
        """Another user, with no role anywhere, signed in on the web. (Joining by link: test_join.py.)"""
        async with open_services(self.app.state.ctx) as services:
            workspace = await services.users.repo.first_workspace()
            assert workspace is not None, "make the admin first"
            await services.users.create_user(workspace.id, email, name, PASSWORD)
            await services.session.commit()
        return await self.sign_in(email)

    async def device(self, web: httpx.AsyncClient, name: str) -> tuple[httpx.AsyncClient, str]:
        """A device of the user signed in on `web`, connected through the real OAuth flow: its client and token."""
        token = await device_token(self, web, name)
        return self.client(token), token


@pytest.fixture
def hub(app) -> Hub:  # type: ignore[no-untyped-def]
    return Hub(app)


class MovingClock:
    def __init__(self) -> None:
        self.at = datetime.now(UTC)

    def now(self) -> datetime:
        return self.at

    def advance(self, by: timedelta) -> None:
        self.at += by


@pytest.fixture
def clock(app) -> MovingClock:  # type: ignore[no-untyped-def]
    """Replaces the app's clock: time passes only when the test says so."""
    moving = MovingClock()
    app.state.ctx.clock = moving
    return moving


def key() -> str:
    return uuid.uuid4().hex


# Remote storage fixtures (plan 002); imported here so every integration test can ask for them by name.
from tests.integration.storage_support import bucket, remote_hub, s3_endpoint, switch, switch_hub  # noqa: E402, F401


@pytest.fixture
def resend_stub() -> Iterator[ResendStub]:
    """The in-process Resend stand-in of tests/integration/mail_support.py, stopped after the test."""
    stub = ResendStub().start()
    yield stub
    stub.stop()
