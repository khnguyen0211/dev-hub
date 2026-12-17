"""Server administration commands (run inside the server container).

python -m app.cli create-owner --email owner@example.com [--name Owner]
    the password comes from DEVHUB_OWNER_PASSWORD, else a prompt
python -m app.cli create-machine --name test-pc [--role member]
    prints the token once
python -m app.cli storage check
    remote storage: list, write, read back one small object (plan 002); exit 1 when a step fails
python -m app.cli storage verify [--deep]
    every file recorded as remote is in the configured bucket, size and sha256 equal (--deep: downloaded and
    hashed); read only; exit 1 on any problem. Run it with the new bucket's keys before switching provider.
"""

import argparse
import asyncio
import getpass
import os
import sys

from sqlalchemy import select

from app.config import get_settings
from app.main import build_context
from app.modules.identity.models import User
from app.services import Services
from app.shared.actor import OwnerUser


async def _create_owner(email: str, name: str, password: str) -> None:
    ctx = build_context(get_settings())
    async with ctx.db.sessions() as session:
        owner = await Services(ctx, session).identity.create_owner(email, password, name)
    await ctx.db.dispose()
    print(f"Owner {owner.name} <{email}> created. Sign in to the web UI.")


async def _create_machine(name: str, role: str) -> None:
    ctx = build_context(get_settings())
    async with ctx.db.sessions() as session:
        user = await session.scalar(select(User).limit(1))
        if user is None:
            raise SystemExit("Create the owner first: python -m app.cli create-owner --email …")
        actor = OwnerUser(user.id, user.workspace_id, user.display_name)
        created = await Services(ctx, session).identity.create_machine(actor, name, role)
    await ctx.db.dispose()
    print(f"Machine {name} ({role}) created. Its token, shown once:\n{created.token}")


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


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    owner = sub.add_parser("create-owner")
    owner.add_argument("--email", required=True)
    owner.add_argument("--name", default="Owner")
    machine = sub.add_parser("create-machine")
    machine.add_argument("--name", required=True)
    machine.add_argument("--role", choices=["owner", "member"], default="member")
    storage = sub.add_parser("storage")
    storage.add_argument("action", choices=["check", "verify"])
    storage.add_argument("--deep", action="store_true", help="verify: download and hash every file")
    args = parser.parse_args()
    if args.command == "storage":
        return asyncio.run(_storage_check() if args.action == "check" else _storage_verify(args.deep))
    if args.command == "create-owner":
        password = os.environ.get("DEVHUB_OWNER_PASSWORD") or getpass.getpass("Owner password (12+ characters): ")
        asyncio.run(_create_owner(args.email, args.name, password))
    else:
        asyncio.run(_create_machine(args.name, args.role))
    return 0


if __name__ == "__main__":
    sys.exit(main())
