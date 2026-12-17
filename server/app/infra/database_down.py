"""Whether an error means the database cannot be reached now, so the caller may try again (plan 003 D7).

Classified by what happened, not by exception class alone: SQLAlchemy maps many errors the database *answered*
(disk full 53100, deadlock 40P01, a wrong password 28P01) to `OperationalError` too, and those must stay a 500 with
a stack trace, never "try again in 5 s". Down means: the connection was lost or never made (no SQLSTATE, SQLSTATE
class 08, the server shutting down 57P01-57P03, too many connections 53300), the pool is exhausted, or the network
could not reach the host.
"""

import errno
import socket

from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout

RETRY_AFTER_SECONDS = 5
_DOWN_STATES = {"57P01", "57P02", "57P03", "53300"}
_UNREACHABLE = {errno.EHOSTUNREACH, errno.ENETUNREACH, errno.ECONNREFUSED, errno.ECONNRESET}


def is_database_down(exc: BaseException) -> bool:
    if isinstance(exc, PoolTimeout):
        return True
    if isinstance(exc, DBAPIError):
        if exc.connection_invalidated or isinstance(exc, InterfaceError):
            return True
        if isinstance(exc, OperationalError):
            state = sqlstate_of(exc)
            return state is None or state.startswith("08") or state in _DOWN_STATES
        return False
    if isinstance(exc, (ConnectionError, TimeoutError, socket.gaierror)):  # connect refused, timed out, host gone
        return True
    return isinstance(exc, OSError) and exc.errno in _UNREACHABLE


def sqlstate_of(exc: BaseException) -> str | None:
    state = getattr(getattr(exc, "orig", None), "sqlstate", None)
    return state if isinstance(state, str) else None


def describe(exc: BaseException) -> dict[str, str | None]:
    """Log fields that tell an outage from a database that answered: class, driver class, SQLSTATE."""
    orig = getattr(exc, "orig", None)
    return {
        "error": type(exc).__name__,
        "driver_error": type(orig).__name__ if orig else None,
        "sqlstate": sqlstate_of(exc),
    }
