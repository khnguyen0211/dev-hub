"""Console output of the repository's scripts (plan 003 I29).

On Windows a console or a redirected stream is often cp1252: printing an arrow, a quoted answer or Vietnamese text
then raises, and the crash hides the message that mattered (it hid an e2e failure once). Every script entry point
calls `use_utf8_console()` first.
"""

import sys
from typing import TextIO


def use_utf8_console(*streams: TextIO) -> None:
    """Writes UTF-8 to stdout and stderr (or the given streams); a character that still cannot be written becomes `?`
    instead of an exception. Streams that cannot be reconfigured (a test's capture) are left alone."""
    for stream in streams or (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
