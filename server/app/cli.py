"""Server administration commands (run inside the server container).

python -m app.cli create-owner --email owner@example.com [--name Owner]
    creates the first user, who is the server's admin; the password comes from DEVHUB_OWNER_PASSWORD, else a
    prompt. Other users join through a project's invitation link.
python -m app.cli storage check
    remote storage: list, write, read back one small object (plan 002); exit 1 when a step fails
python -m app.cli storage verify [--deep]
    every file recorded as remote is in the configured bucket, size and sha256 equal (--deep: downloaded and
    hashed); read only; exit 1 on any problem. Run it with the new bucket's keys before switching provider.
python -m app.cli names check [--project NAME]
    names that differ only in letter case, or a folder and a file with one name, in one project (plan 005 D5.5);
    read only, never migrates; exit 1 when any. scripts/prod/update.sh runs it before starting a new version.
"""

import argparse
import asyncio
import getpass
import io
import os
import sys

from app.config import get_settings
from app.infra.names_report import read_entries
from app.main import build_context
from app.services import open_services
from app.shared.names import find_name_clashes


async def _create_owner(email: str, name: str, password: str) -> None:
    ctx = build_context(get_settings())
    async with open_services(ctx) as services:
        admin = await services.users.create_admin(email, password, name)
    await ctx.db.dispose()
    print(f"User {admin.name} <{admin.email}> created (admin). Sign in to the web UI.")


async def _storage_check() -> int:
    ctx = build_context(get_settings())
    storage = ctx.storage
    print(f"remote: {storage.guard.name} · state at start: {storage.guard.state} · keys under {storage.key_root}/")
    results = await storage.check_remote()
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    await ctx.db.dispose()
    return 0 if all(ok for _, ok, _ in results) else 1


async def _storage_verify(deep: bool) -> int:
    ctx = build_context(get_settings())
    storage = ctx.storage
    try:
        if not storage.guard.configured:
            print("FAIL  no remote configured (DEVHUB_STORAGE_REMOTE is empty)")
            return 1
        checked, problems = await storage.verify_remote(deep)
    finally:
        await ctx.db.dispose()
    for problem in problems[:50]:
        print(f"FAIL  {problem}")
    more = " (first 50 shown)" if len(problems) > 50 else ""
    print(f"{'PASS' if not problems else 'FAIL'}  {checked} files checked, {len(problems)} problems{more}")
    return 0 if not problems else 1


async def _names_check(project: str | None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # a path may hold any character; a console must not stop the check
        sys.stdout.reconfigure(errors="backslashreplace")
    ctx = build_context(get_settings())
    try:
        clashes = find_name_clashes(await read_entries(ctx.db.engine, project))
    finally:
        await ctx.db.dispose()
    for first, other in clashes:
        print(f"{first.project}: {first.label()} vs {other.label()}")
    if clashes:
        print(f"{len(clashes)} name(s) clash. Rename one of each pair (web, or devhub push and delete), then rerun.")
        return 1
    print("no names clash (letter case, folder and file)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    owner = sub.add_parser("create-owner")
    owner.add_argument("--email", required=True)
    owner.add_argument("--name", default="Owner")
    storage = sub.add_parser("storage")
    storage.add_argument("action", choices=["check", "verify"])
    storage.add_argument("--deep", action="store_true", help="verify: download and hash every file")
    names = sub.add_parser("names")
    names.add_argument("action", choices=["check"])
    names.add_argument("--project", help="only this project (by name)")
    args = parser.parse_args()
    if args.command == "names":
        return asyncio.run(_names_check(args.project))
    if args.command == "storage":
        return asyncio.run(_storage_check() if args.action == "check" else _storage_verify(args.deep))
    password = os.environ.get("DEVHUB_OWNER_PASSWORD") or getpass.getpass("Password (12+ characters): ")
    asyncio.run(_create_owner(args.email, args.name, password))
    return 0


if __name__ == "__main__":
    sys.exit(main())
