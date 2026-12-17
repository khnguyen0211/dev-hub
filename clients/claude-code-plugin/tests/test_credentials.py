"""The credentials file: round trip, mode, atomic write, damage, and the renewal lock."""

import os
import stat
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from devhub_cli import credentials as store
from devhub_cli.config import CliError
from devhub_cli.credentials import Credentials
from tests.fake_hub import private_home

SAMPLE = Credentials("https://hub.example.com", "client-1", 53682, "dev-pc", "dha_secret", 1.5, "dhr_secret")


class CredentialsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(private_home(self))
        self.path = self.home / "dev-hub" / "credentials.json"

    def test_round_trip_and_delete(self) -> None:
        self.assertIsNone(store.load())
        store.save(SAMPLE)
        self.assertEqual(store.credentials_path(), self.path)
        self.assertEqual(store.load(), SAMPLE)
        store.delete()
        store.delete()
        self.assertIsNone(store.load())

    @unittest.skipIf(os.name == "nt", "Windows protects the file by the folder's permissions")
    def test_only_the_user_can_read_it(self) -> None:
        store.save(SAMPLE)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_a_failed_write_keeps_the_old_file_and_leaves_nothing_behind(self) -> None:
        store.save(SAMPLE)
        with mock.patch("devhub_cli.credentials.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                store.save(replace(SAMPLE, access_token="dha_new"))
        self.assertEqual(store.load(), SAMPLE)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["credentials.json"])

    def test_a_damaged_file_is_an_error_that_does_not_quote_it(self) -> None:
        self.path.parent.mkdir()
        for content in ("{broken dhr_secret", '{"server": "x", "refresh_token": "dhr_secret"}', "[]"):
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(CliError) as caught:
                    store.load()
                self.assertNotIn("dhr_secret", str(caught.exception))
                self.assertIn("devhub login", str(caught.exception))

    def test_the_tokens_are_not_in_the_repr(self) -> None:
        self.assertNotIn("secret", repr(SAMPLE))


class RenewalLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.lock = Path(private_home(self)) / "dev-hub" / "credentials.json.lock"

    def test_one_holder_at_a_time(self) -> None:
        inside, most = 0, 0
        guard = threading.Lock()

        def work() -> None:
            nonlocal inside, most
            with store.renewal_lock():
                with guard:
                    inside += 1
                    most = max(most, inside)
                time.sleep(0.02)
                with guard:
                    inside -= 1

        threads = [threading.Thread(target=work) for _ in range(5)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(most, 1)
        self.assertFalse(self.lock.exists())

    def test_a_lock_left_by_a_dead_command_is_taken_over(self) -> None:
        self.lock.parent.mkdir()
        self.lock.write_text("dead", encoding="utf-8")
        old = time.time() - store.LOCK_STALE_SECONDS - 5
        os.utime(self.lock, (old, old))
        with store.renewal_lock():
            self.assertNotEqual(self.lock.read_text(encoding="utf-8"), "dead")

    def test_a_lock_that_stays_is_an_error_with_the_way_out(self) -> None:
        self.lock.parent.mkdir()
        self.lock.write_text("alive", encoding="utf-8")
        with mock.patch.object(store, "LOCK_WAIT_SECONDS", 0.2), self.assertRaises(CliError) as caught:
            with store.renewal_lock():
                pass
        self.assertIn("credentials.json.lock", str(caught.exception))
        self.assertEqual(self.lock.read_text(encoding="utf-8"), "alive")


if __name__ == "__main__":
    unittest.main()
