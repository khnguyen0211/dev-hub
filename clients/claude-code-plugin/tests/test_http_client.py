"""HTTP client tests against a local stdlib server: multipart body and length, error mapping, verified downloads."""

import hashlib
import http.client
import io
import json
import ssl
import tempfile
import threading
import unittest
from contextlib import redirect_stderr
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli.config import CliError
from devhub_cli.http import ApiError, Client, Unreachable, Upload
from devhub_cli.multipart import multipart_body
from tests.fake_hub import ScriptedHub

PAYLOAD = b"MZ installer bytes\n" * 1000


class Handler(BaseHTTPRequestHandler):
    seen: dict[str, Any] = {}

    def log_message(self, *args: Any) -> None:  # keep test output quiet
        pass

    def do_POST(self) -> None:  # noqa: N802 (http.server naming)
        length = int(self.headers["Content-Length"])
        body = self.rfile.read(length)
        Handler.seen = {"length": length, "body": body, "type": self.headers["Content-Type"],
                        "auth": self.headers["Authorization"], "agent": self.headers["User-Agent"]}
        self._json(201, {"ok": True})

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api/v1/missing"):
            self._json(404, {"error": {"code": "not_found", "message": "No such build.", "details": {}}})
        elif self.path.startswith("/file"):
            self.send_response(200)
            self.send_header("Content-Length", str(len(PAYLOAD)))
            self.end_headers()
            self.wfile.write(PAYLOAD)
        else:
            self._json(200, {"path": self.path})

    def _json(self, status: int, data: dict[str, Any]) -> None:
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class FixedToken:
    """A session whose token never changes."""

    def __init__(self, url: str) -> None:
        self.url = url

    def access_token(self) -> str:
        return "dha_test_token"

    def renew(self, rejected: str) -> str:
        return rejected


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.client = Client(FixedToken(f"http://127.0.0.1:{cls.server.server_port}"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_multipart_sends_meta_and_files_with_exact_length(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Setup.msi"
            path.write_bytes(PAYLOAD)
            self.client.multipart("/api/v1/x", "meta", {"version": "1.0"}, [Upload("file0", "Setup.msi", path)])
        seen = Handler.seen
        self.assertEqual(seen["length"], len(seen["body"]))
        self.assertIn(b'name="meta"', seen["body"])
        self.assertIn(b'{"version": "1.0"}', seen["body"])
        self.assertIn(b'name="file0"; filename="Setup.msi"', seen["body"])
        self.assertIn(PAYLOAD, seen["body"])
        self.assertTrue(seen["type"].startswith("multipart/form-data; boundary=devhub-"))
        self.assertEqual(seen["auth"], "Bearer dha_test_token")
        self.assertTrue(seen["agent"].startswith("devhub-cli/"))

    def test_query_values_are_encoded_and_none_dropped(self) -> None:
        answer = self.client.get("/api/v1/q", path="a b/c.md", build=None, has_errors=True)
        self.assertEqual(answer["path"], "/api/v1/q?path=a+b%2Fc.md&has_errors=true")

    def test_server_error_becomes_api_error_with_code(self) -> None:
        with self.assertRaises(ApiError) as caught:
            self.client.get("/api/v1/missing")
        self.assertEqual((caught.exception.status, caught.exception.error_code), (404, "not_found"))

    def test_download_keeps_file_only_when_sha_matches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.msi"
            sha = self.client.download("/file", good, hashlib.sha256(PAYLOAD).hexdigest())
            self.assertEqual((good.read_bytes(), sha), (PAYLOAD, hashlib.sha256(PAYLOAD).hexdigest()))
            bad = Path(tmp) / "bad.msi"
            with self.assertRaises(CliError):
                self.client.download("/file", bad, "0" * 64)
            self.assertFalse(bad.exists())
            self.assertEqual(list(Path(tmp).glob("*.devhub-part")), [])

    def test_unreachable_server_is_a_cli_error(self) -> None:
        pauses: list[float] = []
        client = Client(FixedToken("http://127.0.0.1:1"), sleep=pauses.append)
        with redirect_stderr(io.StringIO()) as stderr, self.assertRaises(CliError) as caught:
            client.get("/api/v1/meta")
        self.assertIn("Cannot reach http://127.0.0.1:1", str(caught.exception))
        self.assertEqual(pauses, [2, 10])
        self.assertEqual(stderr.getvalue().splitlines(), ["connection lost, trying again (2 of 3)…",
                                                          "connection lost, trying again (3 of 3)…"])


class LostConnectionTest(unittest.TestCase):
    """Plan 009 D5.3: what may be repeated is, three times at most; the rest is sent once."""

    def setUp(self) -> None:
        self.hub = ScriptedHub()
        self.addCleanup(self.hub.close)
        self.pauses: list[float] = []
        self.client = Client(FixedToken(self.hub.url), sleep=self.pauses.append)
        quiet = redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "a.log"
        self.file.write_bytes(PAYLOAD)

    def upload(self) -> Any:
        return self.client.multipart("/runs", "meta", {"client_key": "k1"}, [Upload("file0", "a.log", self.file)])

    def test_an_upload_whose_answer_is_lost_is_sent_again_with_its_key(self) -> None:
        self.hub.script = ["lost", "half", (201, {"number": 1})]
        self.assertEqual(self.upload(), {"number": 1})
        self.assertEqual((self.hub.keys, self.pauses), (["k1"] * 3, [2, 10]))

    def test_retry_after_is_used_up_to_a_minute(self) -> None:
        self.hub.script = [(503, {}, "7"), (503, {}, "3600"), (201, {"number": 1})]
        self.upload()
        self.assertEqual(self.pauses, [7, 60])

    def test_the_third_503_is_the_answer(self) -> None:
        error = {"error": {"code": "unavailable", "message": "The database is away.", "details": {}}}
        self.hub.script = [(503, error)] * 3
        with self.assertRaises(ApiError) as caught:
            self.upload()
        self.assertEqual((caught.exception.status, len(self.hub.keys)), (503, 3))

    def test_a_refusal_is_not_repeated(self) -> None:
        for status in (400, 409, 413, 422, 500):
            self.hub.script, self.hub.keys = [(status, {"error": {"code": "x", "message": "No."}})], []
            with self.assertRaises(ApiError):
                self.upload()
            self.assertEqual(len(self.hub.keys), 1, status)

    def test_a_refusal_sent_before_the_end_of_the_upload_is_shown(self) -> None:
        """Over a real socket: the server answers and closes with most of the body unsent, which Windows reports as an
        aborted connection without the answer. It is asked once more without the body, never sent three times."""
        self.file.write_bytes(b"x" * 40_000_000)
        self.hub.script = ["early 413"] * 6
        with self.assertRaises(ApiError) as caught:
            self.upload()
        self.assertEqual(caught.exception.status, 413)
        self.assertLessEqual(len(self.hub.paths), 2)
        self.assertEqual(self.pauses, [])
        self.file.unlink()  # Windows refuses this while the upload still holds the file open

    def test_a_tls_connection_closed_early_is_asked_again_too(self) -> None:
        """Python 3.12 and older report it as an SSL error, not as a broken pipe."""
        self.hub.script = [(413, {"error": {"code": "too_large", "message": "The file is too large."}})]
        whole = http.client.HTTPConnection.request

        def send(connection: Any, method: str, url: str, body: Any = None, headers: Any = None) -> None:
            if body is not None:
                raise ssl.SSLEOFError(8, "EOF occurred in violation of protocol")
            headers = {k: v for k, v in headers.items() if k != "Content-Length"}  # the scripted hub waits for no body
            whole(connection, method, url, headers=headers)

        with mock.patch.object(http.client.HTTPConnection, "request", send), self.assertRaises(ApiError) as caught:
            self.upload()
        self.assertEqual((caught.exception.status, self.pauses), (413, []))

    def test_a_small_request_that_is_reset_is_unreachable_not_refused(self) -> None:
        """Asked again without its body, a token renewal got a 400, which was shown as an expired sign-in."""
        self.hub.script = [(400, {"error": "invalid_request"})]
        with mock.patch.object(http.client.HTTPConnection, "request", side_effect=ConnectionResetError(10054, "reset")):
            with self.assertRaises(Unreachable):
                self.client.post("/token", {"grant_type": "refresh_token"})
        self.assertEqual(self.hub.paths, [])

    def test_a_file_that_cannot_be_read_is_not_a_lost_connection(self) -> None:
        self.hub.script = ["lost"] * 3
        with mock.patch.object(Path, "open", side_effect=PermissionError(13, "Permission denied")):
            with self.assertRaises(CliError) as caught:
                self.upload()
        self.assertEqual(str(caught.exception), f"Cannot read {self.file}: Permission denied. Nothing was stored.")
        self.assertEqual(self.pauses, [])
        self.file.unlink()
        with self.assertRaises(CliError) as caught:
            self.upload()
        self.assertIn("Cannot read", str(caught.exception))

    def test_a_log_that_grows_between_two_tries_is_sent_whole(self) -> None:
        self.hub.script = ["lost", (201, {"number": 1})]
        self.client.sleep = lambda _: self.file.write_bytes(PAYLOAD + b"one more line")
        self.assertEqual(self.upload(), {"number": 1})
        self.assertIn(b"one more line", self.hub.bodies[-1])

    def test_what_is_written_while_the_body_is_sent_stays_out(self) -> None:
        body, headers = multipart_body("devhub-x", "meta", b"{}", [Upload("file0", "a.log", self.file)])
        self.file.write_bytes(PAYLOAD + b"later")
        sent = b"".join(body)
        self.assertEqual(len(sent), int(headers["Content-Length"]))
        self.assertNotIn(b"later", sent)
        body, _ = multipart_body("devhub-x", "meta", b"{}", [Upload("file0", "a.log", self.file)])
        self.file.write_bytes(b"")
        with self.assertRaises(CliError):
            b"".join(body)

    def test_a_post_without_a_key_is_sent_once(self) -> None:
        self.hub.script = ["lost", (201, {})]
        with self.assertRaises(Unreachable):
            self.client.post("/folders", {"path": "a"})
        self.assertEqual(self.pauses, [])

    def test_a_download_that_breaks_starts_again_and_leaves_no_part(self) -> None:
        self.hub.script = ["half", (200, {"whole": True})]
        target = self.file.with_name("b.json")
        self.client.download("/file", target, None)
        self.assertEqual(json.loads(target.read_text()), {"whole": True})
        self.assertEqual(list(self.file.parent.glob("*.devhub-part")), [])


if __name__ == "__main__":
    unittest.main()
