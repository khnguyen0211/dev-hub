"""Hourly cleanup of the oauth module (tech design D7): expired requests and codes, clients nobody uses."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING

from app.infra.jobs import JobStep

if TYPE_CHECKING:
    from app.services import Services

CLEANUP_EVERY_SECONDS = 3600.0


def job_steps(open_services: Callable[[], AbstractAsyncContextManager["Services"]]) -> list[JobStep]:
    async def cleanup() -> int:
        async with open_services() as services:
            return await services.oauth.cleanup()

    return [JobStep("oauth-cleanup", cleanup, CLEANUP_EVERY_SECONDS)]
