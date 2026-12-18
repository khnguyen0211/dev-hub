"""Request dependencies: the service container for one session, and the authenticated actor.

Every route except the public ones (health, ready, meta, login, join) depends on `current_actor`, and the web-only
ones on `web_session_actor`; the route inventory tests enforce it.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request, Response

from app.services import AppContext, Services
from app.shared.actor import Actor, require_web_session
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
        actor = await services.tokens.actor_from_access_token(header[7:].strip())
        if actor is None:
            raise Unauthenticated("The device token is unknown, expired or revoked; run `devhub login` again.")
        return actor
    if request.cookies.get(SESSION_COOKIE):
        actor = await web_session_of(request, services)
        if actor is None:
            raise Unauthenticated("Your session has ended; sign in again.")
        require_change_header(request)
        return actor
    raise Unauthenticated("Sign in on the web, or connect this device with `devhub login`.")


async def web_session_of(request: Request, services: Services) -> Actor | None:
    """The user of this browser's session cookie, or None (no cookie, unknown, ended). The one reading of the cookie,
    for `current_actor` and for the public `GET /auth/session`."""
    cookie = request.cookies.get(SESSION_COOKIE)
    return await services.users.actor_from_session(cookie) if cookie else None


ActorDep = Annotated[Actor, Depends(current_actor)]


async def web_session_actor(actor: ActorDep) -> Actor:
    """The routes of requirements FR-10: refused for a device token before anything else happens."""
    require_web_session(actor, "This action")
    return actor


WebSessionDep = Annotated[Actor, Depends(web_session_actor)]


def require_change_header(request: Request) -> None:
    """CSRF: a browser change carries a header that another site's form or link cannot set. Public changes
    (sign-in, join) depend on it directly, signed-in ones through `current_actor`."""
    if request.method not in SAFE_METHODS and request.headers.get(CSRF_HEADER) != "1":
        raise Forbidden("Missing the X-DevHub-Request header on a change made from the web.")


PUBLIC_CHANGE = [Depends(require_change_header)]


def set_session_cookie(response: Response, ctx: AppContext, session_id: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        session_id,
        max_age=ctx.settings.session_days * 86400,
        httponly=True,
        secure=ctx.settings.secure_cookies,
        samesite="lax",
        path="/",
    )
