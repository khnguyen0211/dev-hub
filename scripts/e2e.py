"""End-to-end run of plan 001 scenarios S1–S10 and S12 (AC-2): two machines with the devhub CLI and MCP.

  python scripts/e2e.py                 bring up the Docker stack (compose.yaml), run, leave it running
  python scripts/e2e.py --down          same, then remove the stack and its volumes
  python scripts/e2e.py --url URL --owner-command "CMD"
                                        run against a server already running; CMD creates the owner
                                        (it gets DEVHUB_OWNER_EMAIL and DEVHUB_OWNER_PASSWORD in its env)

The stack must be fresh (no owner yet). Exit code 0 when every scenario passes.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shlex
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from e2e_support.clients import ROOT, StepFailed  # noqa: E402
from e2e_support.scenarios import SCENARIOS, World  # noqa: E402

OWNER_EMAIL = "owner@example.com"


def compose(*args: str, env: dict[str, str] | None = None) -> None:
    subprocess.run(["docker", "compose", "-p", "devhub-e2e", *args], cwd=ROOT, check=True, env=env)


def wait_ready(base: str, seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(base + "/api/ready", timeout=5) as response:
                if response.status == 200:
                    return
        except OSError:
            pass
        time.sleep(1)
    raise SystemExit(f"{base}/api/ready did not answer 200 within {seconds}s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url")
    parser.add_argument("--owner-command")
    parser.add_argument("--down", action="store_true")
    args = parser.parse_args()
    password = "e2e-" + secrets.token_urlsafe(18)
    env = {**os.environ, "DEVHUB_OWNER_EMAIL": OWNER_EMAIL, "DEVHUB_OWNER_PASSWORD": password}
    if args.url:
        base = args.url.rstrip("/")
        if not args.owner_command:
            raise SystemExit("--url needs --owner-command")
        wait_ready(base)
        subprocess.run(shlex.split(args.owner_command), check=True, env=env)
    else:
        base = f"http://localhost:{os.environ.get('DEVHUB_HTTP_PORT', '8080')}"  # compose.yaml publishes this port
        stack_env = {**env, "POSTGRES_PASSWORD": env.get("POSTGRES_PASSWORD", "e2e-" + secrets.token_hex(12))}
        compose("down", "-v", env=stack_env)
        compose("up", "-d", "--build", "--wait", env=stack_env)
        wait_ready(base)
        compose("exec", "-T", "-e", "DEVHUB_OWNER_PASSWORD", "server", "python", "-m", "app.cli", "create-owner",
                "--email", OWNER_EMAIL, env=stack_env)
    failed = 0
    with tempfile.TemporaryDirectory(prefix="devhub-e2e-") as work:
        world = World(base, Path(work), OWNER_EMAIL, password)
        for label, step in SCENARIOS:
            started = time.monotonic()
            try:
                step(world)
                print(f"PASS  {label}  ({time.monotonic() - started:.1f}s)")
            except (StepFailed, Exception) as exc:  # noqa: BLE001 — report every failure, stop at the first
                failed += 1
                print(f"FAIL  {label}: {exc}")
                if not isinstance(exc, StepFailed):
                    traceback.print_exc()
                break
    if args.down and not args.url:
        compose("down", "-v", env={**env, "POSTGRES_PASSWORD": "unused"})
    print("GREEN" if not failed else "RED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
