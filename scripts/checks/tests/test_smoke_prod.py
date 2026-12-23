"""Tests of scripts/smoke_prod.py (plan 004 D9): every check passes against a fake dev-hub that behaves and fails
against one that breaks it; the URL rules; standard library only."""

from __future__ import annotations

import ast
import http.server
import json
import socket
import sys
import threading
import unittest
from unittest import mock
from pathlib import Path

import smoke_prod as sp

GOOD_HEADERS = {
    "Content-Security-Policy": "default-src 'self'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


class FakeHub(http.server.BaseHTTPRequestHandler):
    """Answers like dev-hub behind Caddy; `breaks` (set per test) names what to get wrong."""

    breaks: set[str] = set()
    base = ""

    def version_string(self) -> str:
        return "Caddy" if "server_header" in self.breaks else ""

    def send_header(self, keyword: str, value: str) -> None:
        if keyword == "Server" and not value:
            return  # no Server header, as Caddy with `-Server`
        super().send_header(keyword, value)

    def _answer(self, status: int, body: bytes, kind: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        headers = dict(GOOD_HEADERS)
        if "nosniff" in self.breaks:
            headers.pop("X-Content-Type-Options")
        for name, value in {**headers, **(extra or {})}.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/":
            self._answer(200, b"<!doctype html>", "text/plain" if "home" in self.breaks else "text/html; charset=utf-8")
        elif self.path == "/login":
            page = b"<!doctype html><title>landing</title>" if "app" in self.breaks else b'<!doctype html><div id="root"></div>'
            self._answer(200, page, "text/html; charset=utf-8")
        elif self.path in ("/api/health", "/api/ready"):
            self._answer(503 if "ready" in self.breaks else 200, b'{"status":"ok"}', "application/json")
        elif self.path == "/api/v1/meta":
            meta = b'{"server_version":"0.3.0","mcp_path":"/mcp","commit":"c650089"}'
            self._answer(200, b"[]" if "meta" in self.breaks else meta, "application/json")
        elif self.path == "/.well-known/oauth-authorization-server":
            issuer = "https://other.example.com/" if "issuer" in self.breaks else self.base + "/"
            self._answer(200, json.dumps({"issuer": issuer}).encode(), "application/json")
        else:
            self._answer(404, b"{}", "application/json")

    def do_POST(self) -> None:  # noqa: N802
        self.rfile.read(int(self.headers.get("Content-Length", 0)))  # an unread body makes Windows reset the socket
        if "mcp" in self.breaks:
            self._answer(200, b"{}", "application/json")
        else:
            self._answer(401, b"{}", "application/json",
                         {"WWW-Authenticate": 'Bearer resource_metadata="/.well-known/oauth-protected-resource/mcp"'})

    def log_message(self, *args: object) -> None:
        pass


class FakeHubTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeHub)
        FakeHub.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        FakeHub.breaks = set()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def run_smoke(self) -> tuple[int, list[str]]:
        lines: list[str] = []
        failures = sp.run(sp.parse_target(FakeHub.base), out=lines.append)
        return failures, lines

    def test_a_good_hub_is_green_with_https_checks_skipped(self) -> None:
        failures, lines = self.run_smoke()
        self.assertEqual(failures, 0, lines)
        self.assertEqual(lines[-1], "GREEN")
        self.assertEqual(sum(line.startswith("SKIP") for line in lines), 2)

    def test_each_break_fails_its_check(self) -> None:
        for broken, check in [("home", "1 home page"), ("nosniff", "2 security headers"),
                              ("app", "2 web app at /login"),
                              ("server_header", "2 security headers"), ("ready", "3 /api/ready"),
                              ("meta", "4 /api/v1/meta"), ("issuer", "5 OAuth issuer"),
                              ("mcp", "6 /mcp without a token")]:
            with self.subTest(broken=broken):
                FakeHub.breaks = {broken}
                failures, lines = self.run_smoke()
                self.assertGreaterEqual(failures, 1)
                self.assertTrue(any(line.startswith(f"FAIL  {check}") for line in lines), lines)
                self.assertTrue(lines[-1].startswith("RED"))

    def test_meta_shows_version_and_commit_and_checks_the_deployed_commit(self) -> None:
        failures, lines = self.run_smoke()
        self.assertIn("PASS  4 /api/v1/meta (0.3.0 · c650089)", lines)
        lines = []
        failures = sp.run(sp.parse_target(FakeHub.base), out=lines.append, commit="b0d5ad3")
        self.assertEqual(failures, 1)
        self.assertIn("FAIL  4 /api/v1/meta (0.3.0 · c650089): the server answers commit c650089, expected b0d5ad3", lines)
        for longer in ("c650089ab12", "c650089"):  # a longer --short of another clone, or the same
            lines = []
            self.assertEqual(sp.run(sp.parse_target(FakeHub.base), out=lines.append, commit=longer), 0, lines)

    def test_no_answer_is_a_failure(self) -> None:
        # A network error on every request (refused, timed out); simulated, since a refused connect on Windows
        # takes about 2 s each.
        lines: list[str] = []
        with mock.patch.object(sp, "fetch", side_effect=ConnectionRefusedError("refused")), \
                mock.patch.object(sp, "check_closed_ports", return_value=None):
            failures = sp.run(sp.parse_target("https://dev-hub.cloud"), out=lines.append)
        self.assertGreater(failures, 0)
        self.assertIn("no answer", "\n".join(lines))


class PureChecksTest(unittest.TestCase):
    def test_hsts_is_required_on_https_only(self) -> None:
        answer = sp.Answer(200, dict(GOOD_HEADERS), b"")
        self.assertIsNone(sp.check_headers(answer, https=False))
        self.assertIn("Strict-Transport-Security", sp.check_headers(answer, https=True) or "")
        answer.headers["Strict-Transport-Security"] = "max-age=31536000"
        self.assertIsNone(sp.check_headers(answer, https=True))

    def test_redirect_must_go_to_https_on_the_same_host(self) -> None:
        good = sp.Answer(308, {"Location": "https://dev-hub.cloud/"}, b"")
        self.assertIsNone(sp.check_redirect(good, "dev-hub.cloud"))
        self.assertIsNotNone(sp.check_redirect(sp.Answer(200, {}, b""), "dev-hub.cloud"))
        for status, location in ((301, "http://dev-hub.cloud/"), (301, "https://dev-hub.cloud.evil.example/"),
                                 (302, "https://dev-hub.cloud/")):
            with self.subTest(status=status, location=location):
                self.assertIsNotNone(sp.check_redirect(sp.Answer(status, {"Location": location}, b""),
                                                       "dev-hub.cloud"))

    def test_issuer_ignores_a_trailing_slash(self) -> None:
        answer = sp.Answer(200, {}, b'{"issuer": "https://dev-hub.cloud/"}')
        self.assertIsNone(sp.check_issuer(answer, "https://dev-hub.cloud"))

    def test_an_open_port_fails_and_a_closed_one_passes(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            open_port = listener.getsockname()[1]
            self.assertIn(str(open_port), sp.check_closed_ports("127.0.0.1", (open_port,)) or "")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            closed_port = probe.getsockname()[1]
        self.assertIsNone(sp.check_closed_ports("127.0.0.1", (closed_port,)))


class UrlRulesTest(unittest.TestCase):
    def test_production_https_runs_every_check(self) -> None:
        target = sp.parse_target("https://dev-hub.cloud/")
        self.assertEqual((target.base, target.https, target.local), ("https://dev-hub.cloud", True, False))

    def test_http_only_for_localhost(self) -> None:
        self.assertTrue(sp.parse_target("http://localhost:8090").local)
        self.assertTrue(sp.parse_target("http://127.0.0.1:8090").local)
        with self.assertRaises(sp.UrlRefused):
            sp.parse_target("http://dev-hub.cloud")

    def test_insecure_only_for_https_localhost(self) -> None:
        self.assertTrue(sp.parse_target("https://localhost", insecure=True).https)
        for url in ("https://dev-hub.cloud", "http://localhost:8090"):
            with self.subTest(url=url), self.assertRaises(sp.UrlRefused):
                sp.parse_target(url, insecure=True)

    def test_a_path_or_another_scheme_is_refused(self) -> None:
        for url in ("https://dev-hub.cloud/api", "ftp://dev-hub.cloud", "dev-hub.cloud"):
            with self.subTest(url=url), self.assertRaises(sp.UrlRefused):
                sp.parse_target(url)

    def test_main_exits_2_on_a_refused_url(self) -> None:
        self.assertEqual(sp.main(["http://dev-hub.cloud"]), 2)


class StandardLibraryOnlyTest(unittest.TestCase):
    def test_uses_standard_library_only(self) -> None:
        source = Path(sp.__file__).read_text(encoding="utf-8")
        modules = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module.split(".")[0])
        self.assertEqual(sorted(modules - set(sys.stdlib_module_names)), [])


if __name__ == "__main__":
    unittest.main()
