"""The Resend adapter (plan 008, ADR 0023): one HTTP call per mail, blocking, run by MailService in a thread.

Only this file knows the provider's address, headers and answers. A failure is a MailSendError holding the HTTP status
and a short error name; the provider's own text, the address, the subject and the key are never kept. No retry and no
idempotency key: the service only sends (owner, 2026-12-20).
"""

import json
import re
import urllib.error
import urllib.request
from email.utils import parseaddr
from typing import Any

from app.shared.ports import MailMessage, MailSendError
from app.shared.service_url import service_url_ok

DEFAULT_API_URL = "https://api.resend.com"
KEY_FORMAT = re.compile(r"^re_[A-Za-z0-9_]{16,}$")  # the redaction filter hides the same shape (infra/logging.py)
ADDRESS = re.compile(r'^[^@\s<>"]+@[^@\s<>"]+\.[^@\s<>"]+$')
ERROR_NAME = re.compile(r"^[a-z_]{1,40}$")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would turn the POST into a GET that "succeeds": treat it as the failure it is."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _from_ok(sender: str) -> bool:
    if any(ord(ch) < 32 for ch in sender) or len(sender) > 320:
        return False
    return bool(ADDRESS.match(parseaddr(sender)[1]))


def _message_id(raw: bytes) -> str:
    try:
        found = json.loads(raw).get("id")
    except (ValueError, AttributeError):
        return ""
    return found if isinstance(found, str) else ""


def _error_name(error: urllib.error.HTTPError) -> str:
    try:
        name = json.loads(error.read(2048)).get("name")
    except (ValueError, AttributeError, OSError):
        return "http_error"
    return name if isinstance(name, str) and ERROR_NAME.fullmatch(name) else "http_error"


class ResendSender:
    kind = "resend"

    def __init__(self, api_key: str, api_url: str, from_address: str, user_agent: str) -> None:
        """Raises ValueError(<setting name>) for a wrong value; the factory turns it into "mail is off"."""
        if not KEY_FORMAT.fullmatch(api_key):
            raise ValueError("resend_api_key")
        if not service_url_ok(api_url):
            raise ValueError("resend_api_url")
        if not _from_ok(from_address):
            raise ValueError("mail_from")
        self._key = api_key
        self._endpoint = api_url.rstrip("/") + "/emails"
        self._from = from_address
        # Resend can answer `403 code 1010` to a direct call without a User-Agent.
        self._agent = user_agent
        self._opener = urllib.request.build_opener(_NoRedirect)

    def send_message(self, message: MailMessage, timeout: float) -> str:
        body: dict[str, Any] = {
            "from": self._from,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html:
            body["html"] = message.html
        if message.reply_to:
            body["reply_to"] = [message.reply_to]
        request = urllib.request.Request(  # noqa: S310  (the URL passed service_url_ok: https, or loopback http)
            self._endpoint,
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
                "User-Agent": self._agent,
            },
        )
        try:
            with self._opener.open(request, timeout=timeout) as answer:
                return _message_id(answer.read(65536))
        except urllib.error.HTTPError as exc:
            raise MailSendError(exc.code, _error_name(exc)) from None
        except urllib.error.URLError as exc:
            raise MailSendError(None, "timeout" if isinstance(exc.reason, TimeoutError) else "network") from None
        except TimeoutError:
            raise MailSendError(None, "timeout") from None
        except OSError:
            raise MailSendError(None, "network") from None
