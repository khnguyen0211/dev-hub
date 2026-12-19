"""`GET /api/v1/meta` (plan 005 FR-16): public, answers the version and which commit the server was built from."""

from app.config import MIN_PLUGIN_VERSION, SERVER_VERSION, Settings
from app.main import build_context, create_app
from tests.integration.conftest import Hub


async def test_meta_answers_commit_null_when_unknown(hub: Hub) -> None:
    answer = await hub.client().get("/api/v1/meta")
    assert answer.status_code == 200
    assert answer.json() == {
        "server_version": SERVER_VERSION,
        "min_plugin_version": MIN_PLUGIN_VERSION,
        "mcp_path": "/mcp",
        "commit": None,
    }


async def test_meta_answers_the_commit_it_was_built_from(settings: Settings) -> None:
    app = create_app(build_context(settings.model_copy(update={"commit": "c650089"})))
    try:
        answer = await Hub(app).client().get("/api/v1/meta")
    finally:
        await app.state.ctx.db.dispose()
    assert answer.json()["commit"] == "c650089"
