"""Rehearses the upgrade of a server that holds data, and the way back (plan 009 D9.4).

  python scripts/upgrade_rehearsal.py --from <commit>     the commit production runs (/api/v1/meta names it)

Starts the code of <commit> on fresh volumes, fills it as two users with that commit's CLI, starts the code of this working
tree on the same volumes, compares every answer and every file, uses it with the CLI people have today, goes back to the
old code and forward again. Port: DEVHUB_REHEARSAL_PORT (8091). Everything is removed at the end. Exit code 0 = GREEN.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks.console import use_utf8_console  # noqa: E402
from e2e_support.clients import ROOT, expect  # noqa: E402
from e2e_support.old_images import remove_old_images  # noqa: E402
from e2e_support.scenarios import P, World, s1_set_up  # noqa: E402
from rehearsal_support import answers as data  # noqa: E402
from rehearsal_support.old_stack import Stack, export, git  # noqa: E402

ADMIN_EMAIL, ADMIN_NAME = "an@example.com", "An Tran"
PLUGIN_TODAY = "13f6b32"  # CLI 0.3.2, on users' devices since 2026-12-20: it must work with every later server


class Rehearsal:
    def __init__(self, commit: str, work: Path) -> None:
        self.commit, self.work = commit, work
        self.stack = Stack(int(os.environ.get("DEVHUB_REHEARSAL_PORT", "8091")), "rehearsal-" + secrets.token_hex(12))
        self.old = export(ROOT, commit, work / "old")
        plugin = export(ROOT, PLUGIN_TODAY, work / "plugin", "clients/claude-code-plugin")
        self.password = "rehearsal-" + secrets.token_urlsafe(18)
        self.world = World(self.stack.base, work / "users", ADMIN_EMAIL, self.password,
                           plugin / "clients" / "claude-code-plugin")
        self.head = git(ROOT, "rev-parse", "--short", "HEAD").decode().strip()
        self.answers: dict[str, str] = {}
        self.files: dict[str, str] = {}
        self.old_schema = ""

    def start_old(self) -> str:
        seconds = self.stack.up(self.old, self.commit)
        self.stack.compose(self.old, "exec", "-T", "-e", "DEVHUB_OWNER_PASSWORD", "server", "python", "-m", "app.cli",
                           "create-owner", "--email", ADMIN_EMAIL, "--name", ADMIN_NAME,
                           env={"DEVHUB_OWNER_PASSWORD": self.password})
        self.old_schema = self.stack.schema(self.old)
        return f"ready after {seconds:.0f} s, schema {self.old_schema}"

    def fill(self) -> str:
        s1_set_up(self.world)
        data.fill(self.world)
        return "5 pushes, 3 builds, 3 runs and a deleted one"

    def save(self) -> str:
        self.files = data.downloads(self.world)  # first: a download is written in the activity
        self.answers = data.answers(self.world)
        return f"{len(self.answers)} answers, {len(self.files)} files"

    def start_new(self) -> str:
        seconds = self.stack.up(ROOT, self.head)
        return f"ready after {seconds:.0f} s, schema {self.stack.schema(ROOT)}"

    def compare(self) -> str:
        data.expect_same(self.answers, data.answers(self.world), "after the upgrade")
        data.expect_same(self.files, data.downloads(self.world), "files after the upgrade")
        return f"equal; changed on purpose: {', '.join(data.ALLOWED_CHANGES) or 'nothing'}"

    def new_promises(self) -> str:
        w = self.world
        log = w.write("logs/five/bench.log", "INFO five\n", w.test.folder)
        _, run, _ = w.test.run("push-run", "five", str(log), "--project", "sample-project")
        expect(run["number"] == 5, f"run #4 was deleted, the next one is #{run['number']}, not #5")
        w.write("notes/many-words.txt", data.text_with_many_words())
        w.dev.run("push", "notes")
        return "run numbers go on, a text with 58,000 words is stored"

    def old_cli(self) -> str:
        run = data.old_cli_works(self.world, self.work / "pulled")
        return f"8 commands of CLI 0.3.2, run #{run['number']}"

    def way_back(self) -> str:
        self.save()  # now with what the new code wrote
        schema = self.stack.schema(ROOT)
        if schema != self.old_schema:
            self.stack.downgrade(ROOT, self.old_schema)
        self.stack.up(self.old, self.commit)
        data.expect_same(self.answers, data.answers(self.world), "after the way back")
        data.expect_same(self.files, data.downloads(self.world), "files after the way back")
        self.world.an.ok("GET", f"{P}/runs/5")
        self.answers = data.answers(self.world)  # the downloads above are pulls: they are in the activity now
        return f"schema {schema} → {self.stack.schema(self.old)}, nothing lost"

    def forward_again(self) -> str:
        seconds = self.stack.up(ROOT, self.head)
        data.expect_same(self.answers, data.answers(self.world), "forward again")
        return f"ready after {seconds:.0f} s, schema {self.stack.schema(ROOT)}"

    def steps(self) -> list[tuple[str, Callable[[], str]]]:
        return [("1 start the old code", self.start_old), ("2 fill it with the old CLI", self.fill),
                ("3 save its answers", self.save), ("4 start the new code on the same data", self.start_new),
                ("5 the answers are the same", self.compare), ("6 what is new works", self.new_promises),
                ("7 the CLI of today works", self.old_cli), ("8 the way back", self.way_back),
                ("9 forward again", self.forward_again)]


def main() -> int:
    use_utf8_console()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="commit", required=True, help="the commit production runs")
    args = parser.parse_args()
    commit = git(ROOT, "rev-parse", "--short", args.commit + "^{commit}").decode().strip()
    failed = False
    with tempfile.TemporaryDirectory(prefix="devhub-rehearsal-", ignore_cleanup_errors=True) as work:
        rehearsal = Rehearsal(commit, Path(work))
        try:
            for label, step in rehearsal.steps():
                started = time.monotonic()
                said = step()
                print(f"PASS  {label}: {said}  ({time.monotonic() - started:.0f}s)", flush=True)
        except Exception as exc:  # noqa: BLE001 — the first failure is the result; the stack must still be removed
            failed = True
            print(f"FAIL  {label}: {exc}", flush=True)
            if not isinstance(exc, (AssertionError, RuntimeError)):
                traceback.print_exc()
        finally:
            rehearsal.stack.remove()
            remove_old_images(ROOT)  # the old code built its own version
    print("RED" if failed else "GREEN")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
