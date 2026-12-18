"""The one supervisor of background work (plan 003 A6): a module gives its steps, this file runs them.

A step is one batch that returns how much it did. It runs again at once while it finds work and after
`idle_seconds` when it does not; an exception is logged and the step starts again 30 s later, so a job never stops
the server.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass

log = logging.getLogger("devhub.jobs")
RESTART_SECONDS = 30.0


@dataclass(frozen=True, slots=True)
class JobStep:
    name: str
    run: Callable[[], Awaitable[int]]
    idle_seconds: float


async def supervise(step: JobStep) -> None:
    while True:
        try:
            worked = await step.run()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("background job failed; restarting", extra={"fields": {"job": step.name}})
            await asyncio.sleep(RESTART_SECONDS)
            continue
        await asyncio.sleep(0 if worked else step.idle_seconds)


def start_jobs(steps: Iterable[JobStep]) -> list[asyncio.Task[None]]:
    return [asyncio.create_task(supervise(step), name=step.name) for step in steps]


async def stop_jobs(jobs: list[asyncio.Task[None]]) -> None:
    for job in jobs:
        job.cancel()
    await asyncio.gather(*jobs, return_exceptions=True)
