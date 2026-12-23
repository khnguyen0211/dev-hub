"""Code steps of scripts/check.py: server lint, types, unit tests, contracts; web steps once web/ exists.

Each function returns a list of problems (empty = pass). Tools run through `uv run` in server/ and `npm run`
in web/, so the versions pinned in their lock files are the ones checked.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
from pathlib import Path

from checks import architecture_checks as ac
from checks import contract_checks as ctc
from checks import dependency_checks as dc
from checks.harness_config import config
from checks.harness_rehearsal import check_rehearsal
from checks.integration_shards import run_sharded
from checks import naming_checks as nc
from checks import single_place_checks as spc
from checks import mail_checks as mc
from checks import storage_checks as sc
from checks import version_checks as vc
from checks import web_browser as wb

ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "server"
WEB = ROOT / "web"


def _run(args: list[str], cwd: Path, timeout: int = 900, env: dict[str, str] | None = None) -> list[str]:
    executable = shutil.which(args[0])
    if executable is None:
        return [f"{args[0]} is not installed (needed for: {' '.join(args)})"]
    try:
        done = subprocess.run([executable, *args[1:]], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired:
        return [f"timed out after {timeout}s: {' '.join(args)}"]
    if done.returncode == 0:
        return []
    output = (done.stdout + "\n" + done.stderr).strip()
    return [f"`{' '.join(args)}` failed:\n{output[-3000:]}"]


def server_lint() -> list[str]:
    return _run(["uv", "run", "ruff", "check", "app", "tests", "migrations"], SERVER) + \
        _run(["uv", "run", "ruff", "format", "--check", "app", "tests", "migrations"], SERVER)


def server_types() -> list[str]:
    return _run(["uv", "run", "mypy", "app"], SERVER)


def server_unit() -> list[str]:
    return _run(["uv", "run", "pytest", "-q", "tests/unit"], SERVER)


def contracts() -> list[str]:
    return _run(["uv", "run", "python", "-m", "app.contracts", "check"], SERVER)


def server_integration() -> list[str]:
    """On the test database, which is started when it does not answer and stays up for the next run (its data is in memory)."""
    if "DEVHUB_TEST_DATABASE_URL" not in os.environ:
        try:
            socket.create_connection(("127.0.0.1", 55432), timeout=2).close()
        except OSError:
            if problems := _run(["docker", "compose", "-f", "deploy/compose.test.yaml", "up", "-d", "--wait"], ROOT):
                return problems
    return run_sharded(lambda paths, env: _run(["uv", "run", "pytest", "-q", *paths], SERVER, env=env),
                       SERVER / "tests" / "integration")


def web_static() -> list[str]:
    return _run(["npm", "run", "-s", "typecheck"], WEB) + _run(["npm", "run", "-s", "lint"], WEB)


def web_client_matches_contract() -> list[str]:
    """The generated client must be the one openapi-typescript makes from contracts/openapi.json today."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "api-types.ts"
        problems = _run(["npx", "--no-install", "openapi-typescript", str(ROOT / "contracts" / "openapi.json"),
                         "-o", str(fresh)], WEB)
        if problems:
            return problems
        current = (WEB / "src" / "api" / "api-types.ts").read_text(encoding="utf-8").replace("\r\n", "\n")
        if fresh.read_text(encoding="utf-8").replace("\r\n", "\n") != current:
            return ["web/src/api/api-types.ts is out of date with contracts/openapi.json: run `npm run gen:api` in web/"]
    return []


def web_tests_are_known() -> list[str]:
    groups = config(ROOT).get("tests_by_path", {}).get("complete_before_release", [])
    return wb.check_known(WEB) + wb.check_walks(WEB, [path for group in groups for path in group["paths"]])


def web_unit() -> list[str]:
    return _run(["npm", "run", "-s", "test"], WEB)


def plugin_unit() -> list[str]:
    tests = ROOT / "clients" / "claude-code-plugin" / "tests"
    return _run(["python", "-m", "unittest", "discover", "-s", str(tests), "-p", "test_*.py"], tests.parent)


def code_steps() -> list[tuple[str, object]]:
    """Only parts that exist are checked, so a missing part is never reported as a pass."""
    steps: list[tuple[str, object]] = []
    if (SERVER / "app").is_dir():
        steps += [("server layers and module files (ADR 0007)", lambda: ac.check_server(ROOT)),
                  ("server module edges and transactions (plan 003)", lambda: dc.check_dependencies(ROOT)),
                  ("server storage boundaries (plan 002)", lambda: sc.check_storage(ROOT)),
                  ("server mail boundaries (plan 008)", lambda: mc.check_mail(ROOT)),
                  ("one place per decision (plan 005)", lambda: spc.check_single_places(ROOT)),
                  ("one version for server, web and images (plan 005)", lambda: vc.check_versions(ROOT)),
                  ("server lint (ruff)", server_lint), ("server types (mypy)", server_types),
                  ("server unit tests", server_unit), ("contract snapshots", contracts),
                  ("a list that stops says how to go on", lambda: ctc.check_contracts(ROOT))]
    if nc.ENFORCE:
        steps.append(("no machine identity (ADR 0011)", lambda: nc.check_naming(ROOT)))
    if (ROOT / "clients" / "claude-code-plugin" / "tests").is_dir():
        steps.append(("plugin unit tests", plugin_unit))
    if (WEB / "package.json").is_file():
        steps += [("web counts use countOf", lambda: ac.check_web_counts(ROOT)),
                  ("web pages and walks are known to the checks", web_tests_are_known),
                  ("web client matches the OpenAPI snapshot", web_client_matches_contract),
                  ("web typecheck and lint", web_static), ("web unit tests", web_unit)]
    return steps


def web_builds() -> list[str]:
    """AC-1 and AC-6: the production bundle and the Storybook build both succeed."""
    return _run(["npm", "run", "-s", "build"], WEB) + _run(["npm", "run", "-s", "build-storybook"], WEB)


def full_steps() -> list[tuple[str, object]]:
    steps: list[tuple[str, object]] = [("server integration tests (Postgres)", server_integration),
                                       ("harness in an empty repository", check_rehearsal)]
    if WEB.is_dir():
        steps.append(("web build and Storybook build", web_builds))
    return steps


def changed_steps(paths: list[str] | None) -> list[tuple[str, object]]:
    """Slow steps of `--changed --full` that look only at what the change reaches. scripts/e2e.py runs all of it."""
    landing, pages = (True, None) if paths is None else wb.reach(paths, WEB / "src" / "features")
    grep = wb.tests_for(landing, pages)
    if not grep:
        return []
    shown = ", ".join([*(["landing"] if landing else []), *(["every page of the app"] if pages is None else sorted(pages))])
    return [(f"web pages in a browser ({shown})", lambda: wb.check_pages(WEB, grep, _run))]
