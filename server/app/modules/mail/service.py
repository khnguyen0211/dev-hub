"""The mail service: the one way any module sends mail (plan 008, ADR 0023).

A caller builds a provider-neutral MailMessage in its own module and awaits `ctx.mail.send(message)`. This service only
sends: it keeps no state, never raises, and waits at most `timeout` seconds, so a mail provider that is down, slow or
refusing can never fail or hold up the action that asked for the mail. The reason of a failure goes to the log (the
provider, the HTTP status and a short error name, never an address, a subject, a link or a key).

The provider is whatever MailSender it was given (infra/mail_senders.py picks it from the settings); a fallback chain
is a MailSender that wraps others, so neither this class nor any caller changes for it.
"""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

from app.shared.ports import MailMessage, MailSender, MailSendError, MailStatus

log = logging.getLogger("devhub.mail")
MAIL_TIMEOUT_SECONDS = 5.0
MAIL_THREADS = 4  # its own pool: a hung provider must never take the threads that sign-ins and file reads share


class MailService:
    def __init__(self, sender: MailSender | None, timeout: float = MAIL_TIMEOUT_SECONDS) -> None:
        self.sender = sender
        self.timeout = timeout
        self._pool = ThreadPoolExecutor(max_workers=MAIL_THREADS, thread_name_prefix="mail") if sender else None

    async def send(self, message: MailMessage) -> MailStatus:
        """`off` when the server has no mail provider, `sent`, or `failed` for any reason."""
        sender = self.sender
        if sender is None:
            return "off"
        try:
            call = asyncio.get_running_loop().run_in_executor(self._pool, sender.send_message, message, self.timeout)
            provider_id = await asyncio.wait_for(call, self.timeout)
        except MailSendError as exc:
            log.warning(
                "mail not sent", extra={"fields": {"provider": sender.kind, "status": exc.status, "error": exc.name}}
            )
        except TimeoutError:
            log.warning(
                "mail not sent", extra={"fields": {"provider": sender.kind, "status": None, "error": "timeout"}}
            )
        except Exception:
            log.exception("mail failed unexpectedly", extra={"fields": {"provider": sender.kind}})
        else:
            log.info("mail sent", extra={"fields": {"provider": sender.kind, "provider_id": provider_id}})
            return "sent"
        return "failed"
