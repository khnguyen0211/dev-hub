"""Server administration commands (run inside the server container).

python -m app.cli create-owner --email owner@example.com [--name Owner]
    the password comes from DEVHUB_OWNER_PASSWORD, else a prompt
python -m app.cli create-machine --name test-pc [--role member]
    prints the token once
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
    args = parser.parse_args()
    if args.command == "create-owner":
        password = os.environ.get("DEVHUB_OWNER_PASSWORD") or getpass.getpass("Owner password (12+ characters): ")
        asyncio.run(_create_owner(args.email, args.name, password))
    else:
        asyncio.run(_create_machine(args.name, args.role))
    return 0


if __name__ == "__main__":
    sys.exit(main())
