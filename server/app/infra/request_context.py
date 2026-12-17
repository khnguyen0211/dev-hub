"""The client address of the current request, for code that has no FastAPI `Request` (plan 003 D2.2).

The MCP SDK's OAuth handlers call our provider without the request; the rate limits of registration and
authorization still need the caller's address. This ASGI middleware wraps the whole app (the SDK's routes
included) and keeps the address in a context variable for the duration of the request.
"""

from contextvars import ContextVar

from starlette.types import ASGIApp, Receive, Scope, Send

_address: ContextVar[str] = ContextVar("devhub_client_address", default="unknown")


def address_from_scope(scope: Scope) -> str:
    """The last X-Forwarded-For hop (the one our proxy wrote), else the socket peer.

    Only the proxy reaches the server (compose publishes no server port), and Caddy replaces an incoming
    X-Forwarded-For with the address it saw; a client-supplied value earlier in the list is never used.
    """
    for name, value in scope.get("headers", []):
        if name == b"x-forwarded-for" and value:
            return str(value.decode("latin-1")).split(",")[-1].strip()
    client = scope.get("client")
    return str(client[0]) if client else "unknown"


def client_address() -> str:
    return _address.get()


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        token = _address.set(address_from_scope(scope))
        try:
            await self.app(scope, receive, send)
        finally:
            _address.reset(token)
