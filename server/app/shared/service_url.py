"""The rule for the address of an outside service the server calls (object storage, the mail provider)."""

from urllib.parse import urlparse

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}  # plain http only for a test server on this machine


def service_url_ok(url: str) -> bool:
    """HTTPS, or HTTP on a loopback host; a host name, no path, query or user name."""
    parsed = urlparse(url)
    if not parsed.hostname or parsed.path not in {"", "/"} or parsed.query or parsed.username:
        return False
    try:
        parsed.port  # noqa: B018  (reading it raises ValueError for "https://host:abc")
    except ValueError:
        return False
    return parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in LOCAL_HOSTS)
