"""Runs the steps of scripts/check.py side by side.

A lane is a list of steps that run one after another; the lanes run at the same time. Steps that load the machine in the
same way share a lane, so two test suites of one language never run together. `lanes` of `.claude/harness.json` names
each lane with the first words of its labels; every other step runs in the lane `other`. The results print in the order of the list, each as soon as all before it are known.
"""

from __future__ import annotations

import traceback
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor

Step = tuple[str, Callable[[], list[str]]]
DEFAULT_JOBS = 3


def lane_of(label: str, lanes: dict[str, list[str]]) -> str:
    return next((lane for lane, starts in lanes.items() if label.startswith(tuple(starts))), "other")


def _outcome(step: Callable[[], list[str]]) -> list[str]:
    """The problems of one step. A step that raises is a problem, never a lost result."""
    try:
        return list(step())
    except BaseException as exc:  # noqa: BLE001 — also SystemExit: a result never set would be waited for forever; a broken check must be red, and the other steps must still run
        return [f"the step itself failed: {type(exc).__name__}: {exc}\n{traceback.format_exc()[-1500:]}"]


def _report(label: str, problems: list[str]) -> None:
    print(f"{'PASS' if not problems else 'FAIL'}  {label}", flush=True)
    for problem in problems:
        print(f"      - {problem}", flush=True)


def run_lanes(steps: list[Step], jobs: int, names: dict[str, list[str]]) -> int:
    """Runs every step and returns how many failed."""
    lanes: dict[str, list[int]] = {}
    for index, (label, _) in enumerate(steps):
        lanes.setdefault(lane_of(label, names) if jobs > 1 else "all", []).append(index)
    results: list[Future[list[str]]] = [Future() for _ in steps]

    def run_lane(indexes: list[int]) -> None:
        for index in indexes:
            results[index].set_result(_outcome(steps[index][1]))

    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        for indexes in lanes.values():
            pool.submit(run_lane, indexes)
        for (label, _), result in zip(steps, results, strict=True):
            problems = result.result()
            _report(label, problems)
            failed += bool(problems)
    return failed
