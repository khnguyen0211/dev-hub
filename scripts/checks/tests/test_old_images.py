"""Tests of scripts/e2e_support/old_images.py (ADR 0034): which images a test run removes, and that it never touches others."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from e2e_support.old_images import old_images, remove_old_images

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = "services:\n  db:\n    image: postgres:18.7-alpine\n  server:\n    image: devhub-server:0.5.0\n  proxy:\n    image: devhub-proxy:0.5.0\n"


class OldImages(unittest.TestCase):
    def test_only_our_older_versions(self) -> None:
        listed = ["devhub-server:0.5.0", "devhub-server:0.4.0", "devhub-proxy:0.5.0", "devhub-proxy:0.3.2"]
        self.assertEqual(old_images(COMPOSE, listed), ["devhub-proxy:0.3.2", "devhub-server:0.4.0"])

    def test_other_images_and_the_way_back_stay(self) -> None:
        listed = ["postgres:16-alpine", "devhub-server-tools:0.1.0", "devhub-server:previous", "devhub-server:<none>", ""]
        self.assertEqual(old_images(COMPOSE, listed), [])

    def test_a_compose_file_without_our_tags_removes_nothing(self) -> None:
        self.assertEqual(old_images("services: {}\n", ["devhub-server:0.4.0"]), [])

    def test_the_real_compose_file_names_both_tags(self) -> None:
        text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
        self.assertEqual(old_images(text, ["devhub-server:0.0.1", "devhub-proxy:0.0.1"]), ["devhub-proxy:0.0.1", "devhub-server:0.0.1"])

    def test_removes_without_force(self) -> None:
        calls: list[tuple[str, ...]] = []

        def docker(*args: str) -> str:
            calls.append(args)
            return "devhub-server:0.4.0\ndevhub-server:0.5.0\n" if args[0] == "images" else ""

        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "compose.yaml").write_text(COMPOSE, encoding="utf-8")
            remove_old_images(Path(folder), docker)
        self.assertEqual(calls[1:], [("image", "rm", "devhub-server:0.4.0")])


if __name__ == "__main__":
    unittest.main()
