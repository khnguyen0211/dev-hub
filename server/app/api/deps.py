"""Request dependencies: the service container for one session, and the authenticated actor.

Every route except the public ones (health, ready, meta, login) depends on `current_actor`; the route
inventory test enforces it.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from app.services import AppContext, Services
from app.shared.actor import Actor
from app.shared.errors import Forbidden, Unauthenticated

SESSION_COOKIE = "devhub_session"
CSRF_HEADER = "x-devhub-request"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx  # type: ignore[no-any-return]


async def get_services(request: Request) -> AsyncIterator[Services]:
    ctx = get_ctx(request)
    async with ctx.db.sessions() as session:
        yield Services(ctx, session)


ServicesDep = Annotated[Services, Depends(get_services)]


async def current_actor(request: Request, services: ServicesDep) -> Actor:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        machine = await services.identity.actor_from_token(header[7:].strip())
        if machine is None:
            raise Unauthenticated("The machine token is unknown or revoked; ask the owner for a new one.")
        return machine
    cookie = request.cookies.get(SESSION_COOKIE)
    if cookie:
        owner = await services.identity.actor_from_session(cookie)
        if owner is None:
            raise Unauthenticated("Your session has ended; sign in again.")
        if request.method not in SAFE_METHODS and request.headers.get(CSRF_HEADER) != "1":
            raise Forbidden("Missing the X-DevHub-Request header on a signed-in change.")
        return owner
    raise Unauthenticated("Sign in, or send `Authorization: Bearer <machine token>`.")


ActorDep = Annotated[Actor, Depends(current_actor)]


def client_address(request: Request) -> str:
    """The caller's address for the login limiter.

    Only the proxy reaches the server (compose publishes no server port), and Caddy replaces an incoming
    X-Forwarded-For with the address it saw unless trusted proxies are configured. The last hop is the one our
    proxy wrote, so a client-supplied value earlier in the list is never used.
    """
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"
