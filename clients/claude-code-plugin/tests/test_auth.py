"""Sign-in and renewal against a stand-in dev-hub: PKCE, the listener, one renewal for many commands, sign-out, and
that no token is ever printed."""

import contextlib
import io
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from devhub_cli import auth
from devhub_cli import credentials as store
from devhub_cli.config import CliError, check_url
from devhub_cli.http import Client
from devhub_cli.multipart import Upload
from devhub_cli.loopback import CallbackListener
from devhub_cli.main import main
from tests.fake_hub import FakeHub, private_home


class SignedInCase(unittest.TestCase):
    def setUp(self) -> None:
        private_home(self)
        self.hub = FakeHub()
        self.addCleanup(self.hub.close)
        self.printed = io.StringIO()

    def run_cli(self, *args: str, answer: dict[str, str] | None = None) -> int:
        browser = self.hub.browser(answer or {"code": "dhk_code"})
        with mock.patch("devhub_cli.auth.webbrowser.open", side_effect=browser), \
                contextlib.redirect_stdout(self.printed), contextlib.redirect_stderr(self.printed):
            return main(list(args))

    def login(self) -> None:
        self.assertEqual(self.run_cli("login", self.hub.url, "--device", "dev-pc"), 0, self.printed.getvalue())

    def expire(self) -> None:
        stored = store.load()
        assert stored
        store.save(replace(stored, access_expires_at=time.time() + 30))


class LoginTest(SignedInCase):
    def test_login_registers_signs_in_and_prints_no_token(self) -> None:
        self.login()
        self.assertIn("Signed in as An Tran @ dev-pc", self.printed.getvalue())
        self.assertNotRegex(self.printed.getvalue(), r"dh[akrqi]_")
        client = self.hub.clients["client-1"]
        self.assertEqual(client["client_name"], "devhub CLI (dev-pc)")
        self.assertEqual(client["token_endpoint_auth_method"], "none")
        self.assertEqual(client["redirect_uris"], [self.hub.asked["redirect_uri"]])
        self.assertEqual(self.hub.asked["resource"], self.hub.url + "/mcp")
        stored = store.load()
        assert stored
        self.assertEqual((stored.device, stored.access_token, stored.client_id), ("dev-pc", self.hub.access, "client-1"))

    def test_the_computer_name_becomes_a_valid_device_name(self) -> None:
        # D5.5: lowercased, other characters as `-`, so the connect page can suggest it (DEVICE_NAME on the server).
        with mock.patch("devhub_cli.auth.socket.gethostname", return_value="DESKTOP-7Q_X1.corp.example.com"):
            self.assertEqual(self.run_cli("login", self.hub.url), 0, self.printed.getvalue())
        self.assertEqual(self.hub.clients["client-1"]["client_name"], "devhub CLI (desktop-7q-x1)")

    def test_a_computer_name_with_nothing_usable_suggests_no_device(self) -> None:
        self.assertEqual(auth.device_name_of("__"), "")
        self.assertEqual(auth.device_name_of("-Lab PC-"), "lab-pc")
        self.assertEqual(len(auth.device_name_of("x" * 100)), 63)

    def test_a_device_name_the_server_refuses_stops_before_the_browser(self) -> None:
        """Plan 003 I23: `--device Dev_PC` fails at once (exit 2), with no registration and no browser."""
        for bad in ("Dev_PC", "-dev", "dev pc", "x" * 64):
            with self.subTest(bad=bad):
                self.printed.truncate(0)
                with mock.patch("devhub_cli.auth.webbrowser.open") as browser:
                    self.assertEqual(self.run_cli("login", self.hub.url, f"--device={bad}"), 2)
                browser.assert_not_called()
                self.assertIn("lowercase letters, digits and dashes", self.printed.getvalue())
        self.assertEqual(self.hub.clients, {})
        self.assertIsNone(store.load())

    def test_spaces_around_the_device_name_are_dropped_as_the_server_does(self) -> None:
        self.assertEqual(self.run_cli("login", self.hub.url, "--device=  dev-pc "), 0, self.printed.getvalue())
        self.assertEqual(self.hub.clients["client-1"]["client_name"], "devhub CLI (dev-pc)")

    def test_a_second_login_keeps_its_client_unless_the_server_forgot_it(self) -> None:
        self.login()
        self.login()
        self.assertEqual(len(self.hub.clients), 1)
        self.hub.clients.clear()
        self.login()
        self.assertEqual(len(self.hub.sent("POST /register")), 2)

    def test_another_device_name_or_a_busy_port_registers_again(self) -> None:
        self.login()
        self.assertEqual(self.run_cli("login", self.hub.url, "--device", "lab-laptop"), 0)
        self.assertEqual(self.hub.clients["client-2"]["client_name"], "devhub CLI (lab-laptop)")
        stored = store.load()
        assert stored
        busy = CallbackListener(stored.redirect_port)
        self.addCleanup(busy.close)
        self.login()
        self.assertEqual(len(self.hub.clients), 3)

    def test_a_denied_sign_in_stores_nothing(self) -> None:
        self.assertEqual(self.run_cli("login", self.hub.url, answer={"error": "access_denied"}), 1)
        self.assertIn("Denied in the browser", self.printed.getvalue())
        self.assertIsNone(store.load())

    def test_the_address_must_be_the_one_the_server_is_served_at(self) -> None:
        other = self.hub.url.replace("127.0.0.1", "localhost")
        self.assertEqual(self.run_cli("login", other), 2)
        self.assertIn(f"devhub login {self.hub.url}", self.printed.getvalue())
        for bad in ("hub.example.com", "http://hub.example.com"):
            with self.subTest(bad=bad), self.assertRaises(CliError):
                check_url(bad)

    def test_nobody_answers(self) -> None:
        listener = CallbackListener()
        self.addCleanup(listener.close)
        with self.assertRaises(CliError):
            listener.wait("state", seconds=0.1)


class RenewalTest(SignedInCase):
    def setUp(self) -> None:
        super().setUp()
        self.login()

    def renewals(self) -> int:
        return sum(1 for b in self.hub.sent("POST /token") if b["grant_type"] == "refresh_token" and b["refresh_token"] != "-")

    def test_a_token_about_to_expire_is_renewed_first(self) -> None:
        self.expire()
        self.assertEqual(self.run_cli("whoami"), 0)
        stored = store.load()
        assert stored
        self.assertEqual((self.renewals(), stored.access_token), (1, "dha_access2"))

    def test_a_refused_token_is_renewed_and_the_upload_sent_again_whole(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.log"
            path.write_bytes(b"INFO boot\n" * 100)
            client = Client(auth.open_session())
            self.hub.access = "dha_replaced_on_the_server"
            self.assertEqual(client.multipart("/api/v1/x", "meta", {}, [Upload("file0", "run.log", path)]), {"ok": True})
        uploads = [body["raw"] for body in self.hub.sent("POST /api/v1/x")]
        self.assertEqual(len(uploads), 2)
        self.assertEqual(uploads[0], uploads[1])
        self.assertIn("INFO boot\n" * 100, uploads[0])

    def test_many_commands_renew_once(self) -> None:
        self.expire()
        sessions = [auth.open_session() for _ in range(5)]
        tokens: list[str] = []
        threads = [threading.Thread(target=lambda s=s: tokens.append(s.access_token())) for s in sessions]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((self.renewals(), tokens), (1, ["dha_access2"] * 5))

    def test_a_revoked_sign_in_says_how_to_sign_in_again(self) -> None:
        self.expire()
        self.hub.refuse_refresh = True
        self.assertEqual(self.run_cli("whoami"), 1)
        self.assertIn(f"Run `devhub login {self.hub.url}` again.", self.printed.getvalue())
        self.assertNotRegex(self.printed.getvalue(), r"dh[akrqi]_")

    def test_logout_revokes_at_the_server_and_forgets(self) -> None:
        refresh = self.hub.refresh
        self.assertEqual(self.run_cli("logout"), 0)
        self.assertEqual(self.hub.sent("POST /revoke"), [{"token": refresh, "client_id": "client-1", "client_secret": ""}])
        self.assertIsNone(store.load())
        self.assertEqual(self.run_cli("whoami"), 2)

    def test_logout_forgets_even_when_the_server_is_away(self) -> None:
        stored = store.load()
        assert stored
        store.save(replace(stored, server="http://127.0.0.1:1"))
        self.assertEqual(self.run_cli("logout"), 0)
        self.assertIn("under My devices", self.printed.getvalue())
        self.assertIsNone(store.load())


if __name__ == "__main__":
    unittest.main()
