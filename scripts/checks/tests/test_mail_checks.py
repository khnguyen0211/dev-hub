"""Tests of the mail boundary checks: each rule fails on a violating file and passes where it is allowed."""

import tempfile
import unittest
from pathlib import Path

from checks import dependency_checks as dc
from checks import mail_checks as mc
from checks import single_place_checks as spc


class MailFileTest(unittest.TestCase):
    def test_http_call_and_host_only_in_the_adapter(self) -> None:
        source = "import urllib.request\nfrom urllib import request\nURL = 'https://api.resend.com/emails'\n"
        self.assertEqual(mc.check_mail_file(mc.ADAPTER, source), [])
        problems = mc.check_mail_file("server/app/modules/invitations/service.py", source)
        self.assertEqual(len(problems), 3)
        self.assertIn("(R1)", problems[0])

    def test_other_clients_and_attribute_use_are_caught_and_a_mail_adapter_may_use_them(self) -> None:
        for source in ("import httpx\n", "import smtplib\n", "from http import client\n", "import requests as r\n",
                       "import urllib\nurllib.request.urlopen('x')\n"):
            self.assertTrue(mc.check_mail_file("server/app/modules/runs/service.py", source), source)
            self.assertEqual(mc.check_mail_file("server/app/infra/mail_smtp.py", source.replace("urllib.request", "urllib.parse")), [], source)

    def test_relative_imports_are_resolved(self) -> None:
        for source in ("from ..mail.service import MailService\n", "from ..mail import service\n"):
            problems = mc.check_mail_file("server/app/modules/invitations/service.py", source)
            self.assertEqual(len(problems), 1, source)
            self.assertIn("(R3)", problems[0])
        self.assertEqual(mc.check_mail_file("server/app/modules/mail/service.py", "from .domain import x\n"), [])

    def test_send_message_only_from_the_guard(self) -> None:
        source = "async def f(sender, m):\n    sender.send_message(m, 5.0)\n"
        self.assertEqual(mc.check_mail_file(mc.GUARD, source), [])
        problems = mc.check_mail_file("server/app/modules/invitations/service.py", source)
        self.assertEqual(len(problems), 1)
        self.assertIn("(R2)", problems[0])

    def test_callers_never_import_the_module_or_an_adapter(self) -> None:
        source = "from app.modules.mail.service import MailService\nfrom app.infra.mail_resend import ResendSender\n"
        for allowed in ("server/app/main.py", "server/app/services.py", "server/app/modules/mail/service.py",
                        "server/app/infra/mail_senders.py"):
            self.assertEqual(mc.check_mail_file(allowed, source), [], allowed)
        problems = mc.check_mail_file("server/app/modules/invitations/service.py", source)
        self.assertEqual(len(problems), 2)
        self.assertIn("(R3)", problems[0])

    def test_the_port_and_unrelated_code_pass(self) -> None:
        source = "from app.shared.ports import MailMessage, MailStatus\nimport urllib.parse\nawait ctx.mail.send(m)\n"
        self.assertEqual(mc.check_mail_file("server/app/modules/invitations/service.py", source), [])


class MailTreeTest(unittest.TestCase):
    def test_tree_is_scanned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "server" / "app" / "modules" / "runs" / "service.py"
            bad.parent.mkdir(parents=True)
            bad.write_text("import urllib.request\n", encoding="utf-8")
            self.assertEqual(len(mc.check_mail(Path(tmp))), 1)
            self.assertEqual(mc.check_mail(Path(tmp) / "nowhere"), [])


class MailDesignRulesTest(unittest.TestCase):
    def test_mail_module_has_no_edges_and_invitations_gain_none(self) -> None:
        """The table only. An import of the mail module is refused by R3; `self.ctx.mail` is not a module edge."""
        self.assertEqual(dc.ALLOWED_EDGES["mail"], set())
        self.assertNotIn("mail", dc.ALLOWED_EDGES["invitations"])

    def test_the_invitation_message_must_be_pure(self) -> None:
        self.assertIn("server/app/modules/invitations/mail_content.py", spc.PURE_FILES)
        impure = "from app.infra.logging import redact\n"
        self.assertEqual(len(spc.check_pure("server/app/modules/invitations/mail_content.py", impure)), 1)
        self.assertEqual(spc.check_pure("server/app/modules/invitations/mail_content.py", "import html\n"), [])


if __name__ == "__main__":
    unittest.main()
