"""The pages of a web change, opened in a real browser on fixed data: a step of `check.py --changed --full`.

The complete run is a part of scripts/e2e.py (behind the real proxy). Here only the pages that a change can reach are opened, on a fresh
build served by `vite preview`, so no Docker and no server is needed. A path this file does not know opens every page.
"""

from __future__ import annotations

import re
import socket
import subprocess
import tempfile
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

LANDING = ("web/landing.html", "web/src/landing/", "web/public/", "web/e2e/ui/landing")
# Read by the app only: the landing page takes styles from it, never scripts (landing.test.tsx).
APP_ONLY = ("web/src/api/", "web/src/components/", "web/src/features/", "web/src/lib/", "web/src/app.tsx", "web/src/main.tsx", "web/src/routes.tsx",
            "web/index.html", "web/e2e/ui/ui-layout.spec.ts", "web/e2e/ui/ui-pixels.spec.ts", "web/e2e/support/ui-", "web/e2e/support/mock-api.ts",
            "web/e2e/support/known-defects.ts")
# Not on any page: unit tests, stories, guides, and the walks that need the real server (scripts/e2e.py).
NO_PAGE = re.compile(r"\.test\.tsx?$|\.stories\.tsx$|\.md$|^web/\.storybook/|^web/e2e/[^/]+\.spec\.ts$|^web/playwright\.config\.ts$")
# The pages of web/e2e/support/ui-pages.ts that show a folder of web/src/features/.
PAGES = {
    "activity": ("activity",), "auth": ("login",), "builds": ("builds", "build-archive", "build-file"), "connect": ("connect",),
    "devices": ("devices",), "files": ("files", "file-open"), "invitations": ("invitations",), "join": ("join",), "overview": ("overview",),
    "projects": ("projects", "folder-dialog"), "roadmap": ("roadmap",), "runs": ("runs", "run-log"),
}
IMPORT = re.compile(r"""["'](?:\.\./)+(?:features/)?([a-z-]+)/""")  # also import("…"); a folder that is no feature does no harm
CASE = re.compile(r"""\bpage: "([a-z-]+)"|\beach\("([a-z-]+)\"""")


def users_of(features: Path) -> dict[str, set[str]]:
    """feature -> the features whose code imports from it."""
    found: dict[str, set[str]] = {}
    for file in features.glob("*/**/*.ts*"):
        own = file.relative_to(features).parts[0]
        if not NO_PAGE.search(file.name):
            for other in IMPORT.findall(file.read_text(encoding="utf-8")):
                found.setdefault(other, set()).add(own)
    return found


def reach(paths: list[str], features: Path) -> tuple[bool, set[str] | None]:
    """(is the landing page reached, the reached pages of the app; None for all of them)."""
    landing, touched = False, set()
    for path in paths:
        if not path.startswith("web/") or NO_PAGE.search(path):
            continue
        if path.startswith(LANDING):
            landing = True
        elif path.startswith("web/src/features/") and path.split("/")[3] in PAGES:
            touched.add(path.split("/")[3])
        elif path.startswith(APP_ONLY):
            touched.add("*")
        else:
            landing = True
            touched.add("*")
    users, waiting = users_of(features), list(touched)
    while waiting:
        new = users.get(waiting.pop(), set()) - touched
        touched |= new
        waiting += new
    if touched - PAGES.keys():
        return landing, None
    return landing, {page for feature in touched for page in PAGES[feature]}


def check_known(web: Path) -> list[str]:
    """Every folder of features and every page of the UI check is in PAGES, else a change there would open too little."""
    folders = {f.name for f in (web / "src" / "features").iterdir() if f.is_dir()}
    cases = {a or b for a, b in CASE.findall((web / "e2e" / "support" / "ui-pages.ts").read_text(encoding="utf-8"))}
    named = {page for pages in PAGES.values() for page in pages}
    here = "PAGES in scripts/checks/web_browser.py"
    return [f"{here}: web/src/features/{name} is {'missing' if name in folders else 'gone'}" for name in sorted(folders ^ PAGES.keys())] + \
        [f"{here}: the page {name!r} of web/e2e/support/ui-pages.ts is {'missing' if name in cases else 'gone'}" for name in sorted(cases ^ named)]


def check_walks(web: Path, named: list[str]) -> list[str]:
    """A walk on the real server runs in scripts/e2e.py only: one that `complete_before_release` does not name could change and never run."""
    return [f".claude/harness.json: `complete_before_release` does not name web/e2e/{walk.name}" for walk in sorted((web / "e2e").glob("*.spec.ts"))
            if f"web/e2e/{walk.name}" not in named]


def tests_for(landing: bool, pages: set[str] | None) -> str:
    """The expression for Playwright's --grep, which sees `<file> <title>`."""
    parts = [r"landing[a-z-]*\.spec\.ts "] if landing else []
    if pages is None:
        parts.append(r"(ui-layout|layout-checks)\.spec\.ts ")
    elif pages:
        parts.append(rf"ui-layout\.spec\.ts ({'|'.join(sorted(pages))}), ")
    return "|".join(parts)


def _wait(url: str, server: subprocess.Popen, seconds: int = 30) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end and server.poll() is None:
        try:
            with urllib.request.urlopen(url, timeout=2) as answer:
                return answer.status == 200
        except OSError:
            time.sleep(0.2)
    return False


def check_pages(web: Path, grep: str, run: Callable[..., list[str]]) -> list[str]:
    """Builds into a folder of its own, so a build of another step or a running preview is not disturbed."""
    vite, playwright = "node_modules/vite/bin/vite.js", "node_modules/@playwright/test/cli.js"
    if missing := [tool for tool in (vite, playwright) if not (web / tool).is_file()]:
        return [f"web/{missing[0]} is missing: run `npm ci` in web/"]
    with tempfile.TemporaryDirectory(prefix="web-pages-", ignore_cleanup_errors=True) as out:
        if problems := run(["node", vite, "build", "--outDir", out, "--emptyOutDir", "--logLevel", "warn"], web):
            return problems
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        # node itself, not npm: on Windows ending npm leaves the server running.
        server = subprocess.Popen(["node", vite, "preview", "--outDir", out, "--host", "127.0.0.1", "--port", str(port), "--strictPort"],
                                  cwd=web, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"http://127.0.0.1:{port}"
            if not _wait(f"{url}/landing.html", server):
                return ["`vite preview` did not answer"]
            return run(["node", playwright, "test", "--config", "playwright.ui.config.ts", "--reporter=line", "--grep", grep], web,
                       env={"DEVHUB_E2E_URL": url, "DEVHUB_LANDING_PATH": "/landing.html", "DEVHUB_UI_BASELINE": ""})
        finally:
            server.terminate()
            server.wait(10)
