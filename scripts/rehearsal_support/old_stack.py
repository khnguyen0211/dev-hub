"""The Docker stack of the rehearsal: one set of volumes, started with the code of any commit (plan 009 D9.4).

`Stack.up(folder, commit)` builds and starts the code of `folder` on the volumes that are there, so the same data meets
the old code, the new code and the old code again. Everything is named `devhub-rehearsal`; `remove` takes it all away.
"""

from __future__ import annotations

import io
import os
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

NAME = "devhub-rehearsal"


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True).stdout


def export(root: Path, commit: str, into: Path, *paths: str) -> Path:
    """The files of `commit` (all, or below `paths`) as they are in git, written to `into`."""
    into.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(git(root, "archive", "--format=tar", commit, *paths))) as archive:
        archive.extractall(into, filter="data")
    return into


class Stack:
    def __init__(self, port: int, password: str) -> None:
        self.base = f"http://localhost:{port}"
        self.last: Path | None = None
        # Every setting that .env may hold is given here: no real key and no real address reaches this stack.
        self.env = {**os.environ, "DEVHUB_HTTP_PORT": str(port), "DEVHUB_PUBLIC_URL": self.base,
                    "DEVHUB_SITE_ADDRESS": ":80", "POSTGRES_PASSWORD": password, "DEVHUB_ENVIRONMENT": "e2e",
                    "DEVHUB_STORAGE_REMOTE": "", "DEVHUB_S3_ENDPOINT_URL": "", "DEVHUB_S3_BUCKET": "",
                    "DEVHUB_S3_ACCESS_KEY_ID": "", "DEVHUB_S3_SECRET_ACCESS_KEY": "", "DEVHUB_MAIL_PROVIDER": "",
                    "DEVHUB_MAIL_FROM": "", "DEVHUB_RESEND_API_KEY": "", "DEVHUB_RESEND_API_URL": ""}

    def compose(self, folder: Path, *args: str, env: dict[str, str] | None = None) -> str:
        done = subprocess.run(["docker", "compose", "-p", NAME, "--project-directory", str(folder), "-f",
                               str(folder / "compose.yaml"), *args], cwd=folder, env={**self.env, **(env or {})},
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode != 0:
            raise RuntimeError(f"docker compose {' '.join(args)} → {done.returncode}\n{done.stderr[-3000:]}")
        return done.stdout

    def up(self, folder: Path, commit: str) -> float:
        """Builds first, then starts; answers the seconds from the start to the first `ready`."""
        self.last = folder
        env = {"DEVHUB_COMMIT": commit}
        self.compose(folder, "build", env=env)
        self.compose(folder, "up", "-d", "--wait", "db", env=env)
        started = time.monotonic()
        self.compose(folder, "up", "-d", "--wait", env=env)
        while time.monotonic() - started < 180:
            try:
                with urllib.request.urlopen(self.base + "/api/ready", timeout=5) as response:
                    if response.status == 200:
                        return time.monotonic() - started
            except OSError:
                time.sleep(0.5)
        raise RuntimeError("/api/ready did not answer 200 within 180 s")

    def schema(self, folder: Path) -> str:
        return self.compose(folder, "exec", "-T", "db", "psql", "-U", "devhub", "-d", "devhub", "-tAc",
                            "select version_num from alembic_version").strip()

    def downgrade(self, folder: Path, revision: str) -> None:
        """Row 2 of the way back (D8.3): the new image takes the schema down while the server is stopped."""
        self.compose(folder, "stop", "server")
        self.compose(folder, "run", "--rm", "--no-deps", "server", "alembic", "downgrade", revision)

    def remove(self) -> None:
        if self.last is not None:
            self.compose(self.last, "down", "-v", "--remove-orphans")
