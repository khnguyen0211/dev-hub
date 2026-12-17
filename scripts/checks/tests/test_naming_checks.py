"""Tests of the naming check (plan 003 A8): machine identity fails, a computer named as a place passes."""

import unittest

from checks import naming_checks as nc


class NamingTest(unittest.TestCase):
    def test_identifiers_and_labels_fail(self) -> None:
        for line in ("machine_id: UUID", "export function MachineTag() {}", "is_machine: bool",
                     't("Members (machines)")', "Machines and tokens"):
            with self.subTest(line=line):
                self.assertTrue(nc.check_text("server/app/x.py", line))

    def test_a_computer_as_a_place_passes(self) -> None:
        for line in ("Pull the build on the test machine.", "from the dev machine a user pushes files",
                     "each machine installs the plugin", "Not on this machine"):
            with self.subTest(line=line):
                self.assertEqual(nc.check_text("server/app/x.py", line), [])

    def test_a_place_and_an_identity_on_one_line_fails(self) -> None:
        self.assertTrue(nc.check_text("server/app/x.py", "the dev machine sends machine_id"))

    def test_allowed_file_passes(self) -> None:
        nc.ALLOWED_FILES["web/src/x.tsx"] = "test"
        try:
            self.assertEqual(nc.check_text("web/src/x.tsx", "machine_id"), [])
        finally:
            del nc.ALLOWED_FILES["web/src/x.tsx"]


if __name__ == "__main__":
    unittest.main()
