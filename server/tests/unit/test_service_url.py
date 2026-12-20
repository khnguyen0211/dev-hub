"""The address rule for outside services: HTTPS, or HTTP only on this machine."""

import pytest

from app.shared.service_url import service_url_ok


@pytest.mark.parametrize(
    "url",
    [
        "https://api.resend.com",
        "https://api.resend.com/",
        "http://127.0.0.1:8025",
        "http://localhost:9000",
        "http://[::1]:9",
    ],
)
def test_allowed(url: str) -> None:
    assert service_url_ok(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://api.resend.com",
        "ftp://127.0.0.1",
        "https://",
        "https://api.resend.com/v1",
        "https://api.resend.com?x=1",
        "https://user@api.resend.com",
        "api.resend.com",
        "",
        "http://127.0.0.1.evil.com",
        "http://localhost.evil.com",
        "https://api.resend.com:abc",
        "http://user:pw@127.0.0.1",
    ],
)
def test_refused(url: str) -> None:
    assert not service_url_ok(url)
