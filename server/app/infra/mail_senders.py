"""Which mail provider the server uses (plan 008, ADR 0023): the one place that knows the provider names.

`DEVHUB_MAIL_PROVIDER` names one entry of PROVIDERS. A new provider (Gmail through SMTP, SES…) is an adapter file that
implements `MailSender` plus one line here; a fallback chain is a later adapter that wraps several senders and is built
here when the setting is a list. Neither changes a caller or MailService.
"""

import logging
from collections.abc import Callable

from app.config import SERVER_VERSION, Settings
from app.infra.mail_resend import DEFAULT_API_URL, ResendSender
from app.shared.ports import MailSender

log = logging.getLogger("devhub.mail")


def _resend(settings: Settings) -> MailSender:
    return ResendSender(
        settings.resend_api_key.get_secret_value().strip(),
        settings.resend_api_url.strip() or DEFAULT_API_URL,
        settings.mail_from.strip(),
        f"devhub-server/{SERVER_VERSION}",
    )


# Each builder reads its own settings and raises ValueError(<setting name>) for a wrong one.
PROVIDERS: dict[str, Callable[[Settings], MailSender]] = {"resend": _resend}


def build_mail_sender(settings: Settings) -> MailSender | None:
    """None when mail is off: no provider set (quiet), or a wrong setting (one warning that names it)."""
    name = settings.mail_provider.strip().lower()
    if not name:
        return None
    builder = PROVIDERS.get(name)
    if builder is None:
        log.warning("mail is off: wrong setting", extra={"fields": {"setting": "mail_provider"}})
        return None
    try:
        return builder(settings)
    except ValueError as exc:
        log.warning("mail is off: wrong setting", extra={"fields": {"setting": str(exc)}})
        return None
