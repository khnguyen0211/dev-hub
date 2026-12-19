"""Tests of the version check (plan 005 D10.23): one number passes, a drift fails naming the file and its number."""

import json
import unittest

from checks import version_checks as vc


def sample(server: str = "0.3.0", pyproject: str = "0.3.0", web: str = "0.3.0", tag: str = "0.3.0",
           lock: str = "0.3.0") -> dict[str, str]:
    return {
        "server/app/config.py": f'"""Settings."""\nSERVER_VERSION = "{server}"\nMIN_PLUGIN_VERSION = "0.2.0"\n',
        "server/pyproject.toml": f'[project]\nname = "devhub-server"\nversion = "{pyproject}"\n',
        "web/package.json": json.dumps({"name": "devhub-web", "version": web}),
        "server/uv.lock": f'[[package]]\nname = "devhub-server"\nversion = "{lock}"\nsource = {{ editable = "." }}\n',
        "web/package-lock.json": json.dumps({"version": lock, "packages": {"": {"version": lock}}}),
        "compose.yaml": f"services:\n  server:\n    image: devhub-server:{tag}\n  proxy:\n    image: devhub-proxy:0.3.0\n",
    }


class VersionTest(unittest.TestCase):
    def test_one_number_everywhere_passes(self) -> None:
        self.assertEqual(vc.check_texts(sample()), [])

    def test_a_drift_names_the_file_and_both_numbers(self) -> None:
        problems = vc.check_texts(sample(web="0.1.0", tag="0.2.0"))
        self.assertEqual(len(problems), 2)
        self.assertIn("web/package.json version is 0.1.0, server/app/config.py says 0.3.0", problems[0])
        self.assertIn("compose.yaml devhub-server tag is 0.2.0", problems[1])

    def test_a_lock_file_left_behind_fails(self) -> None:
        problems = "\n".join(vc.check_texts(sample(lock="0.2.0")))
        self.assertIn("server/uv.lock devhub-server version is 0.2.0", problems)
        self.assertIn("web/package-lock.json root package version is 0.2.0", problems)

    def test_a_missing_line_fails(self) -> None:
        texts = sample()
        texts["compose.yaml"] = "services: {}\n"
        self.assertIn("compose.yaml devhub-proxy tag is missing", "\n".join(vc.check_texts(texts)))


if __name__ == "__main__":
    unittest.main()
