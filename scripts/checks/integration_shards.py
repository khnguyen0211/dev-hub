"""Runs the server's integration tests in shards, each with a database of its own (plan 009 T2).

Every test empties the tables, so two tests can never share a database; the files of the suite can. Each shard is one pytest
process on `<test database>_<n>`, which tests/integration/conftest.py creates when it is missing. The same tests run as
with `uv run pytest tests/integration`: the shards are checked to hold every test file exactly once.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEFAULT_URL = "postgresql+asyncpg://devhub:devhub-test-only@127.0.0.1:55432/devhub_test"  # as in conftest.py
SHARDS = max(2, min(8, (os.cpu_count() or 4) // 2))  # 8 on the owner's PC, 2 on a CI runner with 4 cores
SLOW = re.compile(r"alembic\(|_names_check\(|s3_endpoint|remote_hub|switch_hub|bucket")  # starts a process or a server


def weight(file: Path) -> int:
    """A rough cost: tests that start alembic or an S3 server take about three times as long as the others."""
    source = file.read_text(encoding="utf-8")
    tests = len(re.findall(r"^(?:async )?def test_", source, re.MULTILINE))
    return tests * (3 if SLOW.search(source) else 1)


def split(files: list[Path], shards: int, cost: Callable[[Path], int] = weight) -> list[list[Path]]:
    """Every file once, the most expensive first to the shard with the least work; no shard is empty."""
    groups: list[list[Path]] = [[] for _ in range(shards)]
    loads = [0] * shards
    for file in sorted(files, key=lambda f: (-cost(f), f.name)):
        lightest = loads.index(min(loads))
        groups[lightest].append(file)
        loads[lightest] += cost(file)
    return [group for group in groups if group]


def run_sharded(run: Callable[[list[str], dict[str, str]], list[str]], folder: Path, shards: int = SHARDS) -> list[str]:
    """`run(pytest arguments, environment)` answers the problems of one shard; all of them are returned."""
    files = sorted(folder.rglob("test_*.py"))
    if not files:
        return [f"{folder}: no integration tests found"]
    base = os.environ.get("DEVHUB_TEST_DATABASE_URL", DEFAULT_URL)
    groups = split(files, shards)

    def shard(index: int) -> list[str]:
        paths = [f.relative_to(folder.parents[1]).as_posix() for f in groups[index]]
        return run(paths, {"DEVHUB_TEST_DATABASE_URL": f"{base}_{index + 1}"})

    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        return [problem for problems in pool.map(shard, range(len(groups))) for problem in problems]
