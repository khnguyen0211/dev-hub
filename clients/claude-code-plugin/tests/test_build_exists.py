"""`devhub publish-build` asks before it sends (plan 009 D5.3, FR-8): the same build again is a success, a version taken by
other files is refused before the first byte."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli import auth
from devhub_cli import main as cli
from devhub_cli.http import ApiError, Client


def published(**files: bytes) -> dict[str, Any]:
    listed = [{"name": n.replace("_", "."), "size": len(c), "sha256": hashlib.sha256(c).hexdigest()} for n, c in files.items()]
    return {"build": {"version": "1.0.0", "revision": 3, "files": listed}, "runs": []}


class BuildExistsTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for name, content in (("a.msi", b"MZ one"), ("b.txt", b"notes")):
            (self.folder / name).write_bytes(content)

    def publish(self, answer: Any) -> tuple[int, dict[str, Any], mock.Mock]:
        given = {"side_effect": answer} if isinstance(answer, Exception) else {"return_value": answer}
        stored = {"version": "1.0.0", "revision": 3, "files": []}
        files = [str(self.folder / name) for name in ("a.msi", "b.txt")]
        with (mock.patch.object(auth, "open_session", return_value=mock.Mock(url="https://hub.example.com")),
              mock.patch.object(Client, "get", **given), mock.patch.object(Client, "multipart", return_value=stored) as upload,
              redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO())):
            code = cli.main(["--json", "publish-build", "1.0.0", *files, "--project", "sample-project"])
        return code, json.loads(stdout.getvalue()), upload

    def test_an_unknown_version_is_uploaded(self) -> None:
        code, data, upload = self.publish(ApiError(404, "not_found", "No such build."))
        self.assertEqual((code, upload.call_count), (0, 1))
        self.assertNotIn("already_published", data)

    def test_the_same_files_are_published_already(self) -> None:
        code, data, upload = self.publish(published(a_msi=b"MZ one", b_txt=b"notes"))
        self.assertEqual((code, data["already_published"], data["version"], upload.call_count), (0, True, "1.0.0", 0))

    def test_other_files_are_refused_and_nothing_is_sent(self) -> None:
        for other in (published(a_msi=b"MZ two", b_txt=b"notes"), published(a_msi=b"MZ one"),
                      published(a_msi=b"MZ one", b_txt=b"notes", c_txt=b"")):
            code, data, upload = self.publish(other)
            self.assertEqual((code, data["code"], upload.call_count), (1, "conflict", 0))
            self.assertEqual(data["fix"], "Publish with a new version, such as 1.0.0-2.")

    def test_any_other_answer_is_reported_as_it_is(self) -> None:
        code, data, upload = self.publish(ApiError(403, "forbidden", "Members only."))
        self.assertEqual((code, data["code"], upload.call_count), (1, "forbidden", 0))


if __name__ == "__main__":
    unittest.main()
