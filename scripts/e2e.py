"""End-to-end run: plan 001 S1–S10 and S12 as two users with one device each (devhub CLI and MCP, both signed in
through the browser flow, plan 003 AC-5), plan 005 S17–S18 (folders from a push, files of builds and runs), plan 009 S20 to S24 (`scenarios_plan009.py`), S26 (`scenarios_trust.py`), plan 003 S13–S15 (invitations, join, revoke), S16 (the database stopped
and started again: 503 with Retry-After, then the same refresh token works; not with `--url`), plan 011 S25 (which page "/" answers), then the browser walks
(Playwright: S11 review, S13 users and S22 many pages, light and dark) and the UI layout check; `--no-browser` skips both.

  python scripts/e2e.py                 bring up the Docker stack (compose.yaml), run, leave it running
  python scripts/e2e.py --down          same, then remove the stack and its volumes
  python scripts/e2e.py --unreachable-remote
                                        the stack's remote storage points at a closed port: every upload
                                        falls back to the disk and must still succeed (plan 002 AC-2)
  python scripts/e2e.py --url URL --owner-command "CMD"
                                        run against a server already running; URL must be its DEVHUB_PUBLIC_URL
                                        (the OAuth issuer); CMD creates the admin An Tran (it gets
                                        DEVHUB_OWNER_EMAIL and DEVHUB_OWNER_PASSWORD in its env)

The stack must be fresh (no user yet). DEVHUB_HTTP_PORT picks the local port (default 8080). Exit code 0 when every scenario passes.
The stack never uses the remote storage keys of .env: no remote, or with --unreachable-remote a closed port.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from e2e_support.clients import ROOT, StepFailed  # noqa: E402
from e2e_support.mail_stub import MailStub, mail_env  # noqa: E402
from e2e_support.old_images import remove_old_images  # noqa: E402
from e2e_support.paging_data import s22_a_project_with_many_pages  # noqa: E402
from e2e_support.scenarios_landing import s25_landing_page  # noqa: E402
from e2e_support.scenarios_mail import s19_invitation_mail  # noqa: E402
from checks.console import use_utf8_console  # noqa: E402
from e2e_support.scenarios import SCENARIOS, World  # noqa: E402
from e2e_support.scenarios_outage import s16_database_down  # noqa: E402
from e2e_support.scenarios_plan009 import SCENARIOS as PLAN009_SCENARIOS  # noqa: E402
from e2e_support.scenarios_records import SCENARIOS as RECORD_SCENARIOS  # noqa: E402
from e2e_support.scenarios_users import SCENARIOS as USER_SCENARIOS  # noqa: E402

ADMIN_EMAIL = "an@example.com"  # the same as scripts/shared/review-common.ps1
ADMIN_NAME = "An Tran"


def storage_env(unreachable: bool) -> dict[str, str]:
    """Remote storage of the e2e stack: off, or a closed port inside the container (never the real bucket)."""
    if not unreachable:  # every key emptied, so the real ones in .env never reach the e2e container
        return {"DEVHUB_ENVIRONMENT": "e2e", "DEVHUB_STORAGE_REMOTE": "", "DEVHUB_S3_ENDPOINT_URL": "",
                "DEVHUB_S3_BUCKET": "", "DEVHUB_S3_ACCESS_KEY_ID": "", "DEVHUB_S3_SECRET_ACCESS_KEY": ""}
    return {"DEVHUB_ENVIRONMENT": "e2e", "DEVHUB_STORAGE_REMOTE": "s3", "DEVHUB_STORAGE_REMOTE_NAME": "closed-port",
            "DEVHUB_S3_ENDPOINT_URL": "http://127.0.0.1:9", "DEVHUB_S3_REGION": "auto", "DEVHUB_S3_BUCKET": "e2e",
            "DEVHUB_S3_ACCESS_KEY_ID": "e2e-not-a-key", "DEVHUB_S3_SECRET_ACCESS_KEY": "e2e-not-a-secret"}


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


def browser_walk(base: str, password: str, mail: bool) -> int:
    """S11, S13 and S22: Playwright signs in as An and walks every page on the data the scenarios left."""
    web = ROOT / "web"
    npm = shutil.which("npm")
    if npm is None or not (web / "node_modules").is_dir():
        print("FAIL  browser walks: npm or web/node_modules missing (run `npm ci` in web/)")
        return 1
    env = {**os.environ, "DEVHUB_E2E_URL": base, "DEVHUB_E2E_EMAIL": ADMIN_EMAIL, "DEVHUB_E2E_PASSWORD": password,
           "DEVHUB_E2E_MAIL": "stub" if mail else ""}  # "stub": the walk expects the invitation e-mail toast
    started = time.monotonic()
    done = subprocess.run([npm, "run", "-s", "e2e"], cwd=web, env=env)
    ok = done.returncode == 0
    print(f"{'PASS' if ok else 'FAIL'}  S11 review, S13 users and S22 many pages in the web, light and dark  ({time.monotonic() - started:.1f}s)"
          + ("  screenshots: test-output/s11/, s13/, s22/" if ok else ""))
    return 0 if ok else 1


def ui_check(base: str, landing: bool) -> int:
    """The layout of every page on fixed data (plan 009 D9.3): four widths, two languages, on the built web behind Caddy.
    `landing`: whether "/" is the landing page there (a server started elsewhere has it off by default)."""
    npm = shutil.which("npm")
    if npm is None:  # browser_walk has said so
        return 1
    started = time.monotonic()
    done = subprocess.run([npm, "run", "-s", "e2e:ui", "--", "--reporter=dot",
                           *([] if landing else ["--grep-invert", "landing.spec"])], cwd=ROOT / "web",
                          env={**os.environ, "DEVHUB_E2E_URL": base, "DEVHUB_UI_BASELINE": ""})
    ok = done.returncode == 0
    print(f"{'PASS' if ok else 'FAIL'}  UI layout, every page at four widths  ({time.monotonic() - started:.1f}s)"
          + ("" if ok else "  pictures: test-output/ui/"))
    return 0 if ok else 1


def main() -> int:
    use_utf8_console()  # failure messages carry arrows and quoted answers
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url")
    parser.add_argument("--owner-command")
    parser.add_argument("--down", action="store_true")
    parser.add_argument("--no-browser", action="store_true", help="skip the browser walks and the UI check (Playwright)")
    parser.add_argument("--unreachable-remote", action="store_true", help="remote storage at a closed port")
    args = parser.parse_args()
    # scripts/dev passes the password it shows the owner; otherwise a fresh random one.
    password = os.environ.get("DEVHUB_E2E_OWNER_PASSWORD") or "e2e-" + secrets.token_urlsafe(18)
    env = {**os.environ, "DEVHUB_OWNER_EMAIL": ADMIN_EMAIL, "DEVHUB_OWNER_PASSWORD": password}
    stub: MailStub | None = None  # only a stack this script starts has the Resend stand-in
    if args.url:
        base = args.url.rstrip("/")
        if not args.owner_command:
            raise SystemExit("--url needs --owner-command")
        wait_ready(base)
        subprocess.run(shlex.split(args.owner_command), check=True, env=env)
    else:
        base = f"http://localhost:{os.environ.get('DEVHUB_HTTP_PORT', '8080')}"  # compose.yaml publishes this port
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True, capture_output=True,
                                text=True).stdout.strip()  # baked into the image; S1 asserts it (plan 005 FR-16)
        stack_env = {**env, "POSTGRES_PASSWORD": env.get("POSTGRES_PASSWORD", "e2e-" + secrets.token_hex(12)),
                     "DEVHUB_COMMIT": commit, "DEVHUB_LANDING": "on", **storage_env(args.unreachable_remote), **mail_env()}
        compose("down", "-v", env=stack_env)
        compose("up", "-d", "--build", "--wait", env=stack_env)
        wait_ready(base)
        compose("exec", "-T", "-e", "DEVHUB_OWNER_PASSWORD", "server", "python", "-m", "app.cli", "create-owner",
                "--email", ADMIN_EMAIL, "--name", ADMIN_NAME, env=stack_env)
        stub = MailStub(ROOT, stack_env)  # the Resend stand-in, inside the server container (plan 008)
        stub.start()
    failed = 0
    with tempfile.TemporaryDirectory(prefix="devhub-e2e-") as work:
        world = World(base, Path(work), ADMIN_EMAIL, password)
        world.commit = None if args.url else commit  # a server started elsewhere answers its own commit
        steps = list(SCENARIOS + RECORD_SCENARIOS + PLAN009_SCENARIOS + USER_SCENARIOS)
        # After S13, which looks at every project An and Binh have.
        steps.append(("S22 a project with many pages", s22_a_project_with_many_pages))
        if args.url:
            print("SKIP  S16 database down, S19 invitation e-mail, S25 landing page and its UI checks (need the stack this script starts)")
        else:  # stop and start the e2e stack's own database container
            def database(up: bool) -> None:
                compose("start" if up else "stop", "db", env=stack_env)

            steps.append(("S16 database down", lambda w: s16_database_down(w, database)))
            assert stub is not None
            mail_stub = stub
            steps.insert(len(steps) - 1, ("S19 invitation e-mail", lambda w: s19_invitation_mail(w, mail_stub)))
            steps.insert(0, ("S25 landing page", s25_landing_page))
        for label, step in steps:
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
    if not failed and not args.no_browser:
        failed += browser_walk(base, password, stub is not None)
        failed += ui_check(base, landing=not args.url)
    if args.down and not args.url:
        compose("down", "-v", env={**env, "POSTGRES_PASSWORD": "unused"})
    if not args.url:
        remove_old_images(ROOT)
    print("GREEN" if not failed else "RED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
