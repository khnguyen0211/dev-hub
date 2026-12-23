"""The files of a build or run are checked before any request (plan 005 D4.4, D9.3): a folder, a missing path and a
letter-case clash are each refused, all listed at once, with the zip command of the system; nothing is sent."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from devhub_cli import auth
from devhub_cli import main as cli
from devhub_cli.http import Client
from devhub_cli.names import name_key
from devhub_cli.record_files import collect_record_files, zip_command


class CollectTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "out" / "Release").mkdir(parents=True)
        for name in ("Setup.exe", "notes.md", "z.txt"):
            (self.root / "out" / "Release" / name).write_bytes(b"x")
        (self.root / "logs").mkdir()
        (self.root / "logs" / "Bench.log").write_bytes(b"a")
        (self.root / "bench.log").write_bytes(b"b")
        (self.root / "setup.msi").write_bytes(b"c")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_plain_files_pass_in_order(self) -> None:
        files, problems = collect_record_files(["setup.msi", "logs/Bench.log"], "build", self.root)
        self.assertEqual(problems, [])
        self.assertEqual([f.name for f in files], ["setup.msi", "Bench.log"])

    def test_a_folder_is_refused_with_two_files_and_the_zip_command(self) -> None:
        for os_name, command in (
            ("nt", "Compress-Archive -Path out/Release -DestinationPath out/Release.zip"),
            ("posix", "zip -r out/Release.zip out/Release"),
        ):
            _, (problem,) = collect_record_files(["out/Release/"], "build", self.root, os_name)
            self.assertEqual(problem.code, "folder_given")
            self.assertEqual(problem.cause, "out/Release/ is a folder; a build takes files only.")
            self.assertEqual(
                problem.fix,
                f"Pass the files (out/Release/notes.md out/Release/Setup.exe), or zip the folder ({command}) "
                "and pass the .zip.",
            )

    def test_a_missing_path_names_the_folder_it_is_relative_to(self) -> None:
        _, (problem,) = collect_record_files(["nope.log"], "run", self.root)
        self.assertEqual((problem.code, problem.cause), ("path_not_found", "nope.log does not exist."))
        self.assertEqual(problem.fix, f"Check the path (it is relative to {self.root}).")

    def test_a_name_that_looks_like_a_secret_is_refused_with_the_other_problems(self) -> None:
        for name in ("credentials.txt", ".env", ".env.example"):
            (self.root / name).write_bytes(b"x")
        given = ["credentials.txt", "nope.log", ".env", "setup.msi", ".env.example"]
        files, problems = collect_record_files(given, "run", self.root)
        self.assertEqual([(p.path, p.code) for p in problems],
                         [("credentials.txt", "secret_name"), ("nope.log", "path_not_found"), (".env", "secret_name")])
        self.assertEqual(problems[0].cause, "credentials.txt looks like a file with secrets.")
        self.assertEqual(problems[0].fix, "Leave it out. Only when the user says it holds no secret: add "
                                          "--allow-secret-name credentials.txt.")
        self.assertEqual([f.name for f in files], ["setup.msi", ".env.example"])

    def test_a_file_in_a_folder_of_secrets_is_refused_as_push_does(self) -> None:
        for folder in ("secrets", ".ssh", "secrets-far-above/app"):
            (self.root / folder).mkdir(parents=True)
            (self.root / folder / "plain.txt").write_bytes(b"x")
        here = self.root / "logs"
        for given in ("../secrets/plain.txt", str(self.root / ".ssh" / "plain.txt")):
            _, problems = collect_record_files([given], "run", here)
            self.assertEqual([p.code for p in problems], ["secret_name"], given)
            files, _ = collect_record_files([given], "run", here, allowed=["plain.txt"])
            self.assertEqual(len(files), 1)
        (self.root / "secrets/sub").mkdir()
        (self.root / "secrets/sub/plain.txt").write_bytes(b"x")
        for given, cwd in (("plain.txt", self.root / "secrets"), ("sub/plain.txt", self.root / "secrets"),
                           ("../secrets/sub/plain.txt", here)):
            _, problems = collect_record_files([given], "run", cwd)
            self.assertEqual([p.code for p in problems], ["secret_name"], given)
        _, problems = collect_record_files(["../secrets-far-above/app/plain.txt"], "run", here)
        self.assertEqual(problems, [])

    def test_a_secret_looking_name_is_allowed_one_by_one(self) -> None:
        for name in ("credentials.txt", ".env"):
            (self.root / name).write_bytes(b"x")
        files, problems = collect_record_files(["credentials.txt", ".env"], "run", self.root, allowed=["credentials.txt"])
        self.assertEqual(([f.name for f in files], [p.path for p in problems]), (["credentials.txt"], [".env"]))

    def test_names_that_differ_only_in_letter_case_clash(self) -> None:
        _, (problem,) = collect_record_files(["logs/Bench.log", "bench.log"], "run", self.root)
        self.assertEqual(problem.code, "name_case_clash")
        self.assertEqual(problem.cause, "bench.log and Bench.log differ only in letter case; dev-hub treats them as one name.")
        _, (twice,) = collect_record_files(["bench.log", "bench.log"], "run", self.root)
        self.assertEqual(twice.code, "name_case_clash")

    def test_every_problem_is_listed(self) -> None:
        _, problems = collect_record_files(["out/Release", "nope.log", "logs/Bench.log", "bench.log"], "run", self.root)
        self.assertEqual([p.code for p in problems], ["folder_given", "path_not_found", "name_case_clash"])

    def test_name_key_matches_the_server(self) -> None:
        self.assertEqual(name_key("Straße.LOG"), name_key("STRASSE.log"))
        self.assertEqual(name_key("e\u0301.txt"), name_key("\u00e9.TXT"))
        self.assertEqual(zip_command("logs", "nt"), "Compress-Archive -Path logs -DestinationPath logs.zip")

    def test_the_cli_sends_nothing_and_exits_2(self) -> None:
        for as_json in (False, True):
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                mock.patch.object(auth, "open_session", return_value=mock.Mock()),
                mock.patch.object(Client, "multipart") as multipart,
                mock.patch.object(cli.Path, "cwd", return_value=self.root),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                args = ["publish-build", "1.0.0", str(self.root / "out" / "Release"), str(self.root / "gone.exe")]
                code = cli.main((["--json"] if as_json else []) + args + ["--project", "p"])
            self.assertEqual(code, 2)
            multipart.assert_not_called()
            lines = stderr.getvalue().splitlines()
            self.assertTrue(lines[0].startswith("error: 2 of the 2 path(s) given for this build have a problem"))
            self.assertEqual(lines[1], "fix:   Fix each path as its line says, then run the command again.")
            self.assertIn("[folder_given]", lines[2])
            self.assertIn("[path_not_found]", lines[3])
            if as_json:
                document = json.loads(stdout.getvalue())
                self.assertEqual([p["code"] for p in document["problems"]], ["folder_given", "path_not_found"])
                self.assertEqual(document["fix"], "Fix each path as its line says, then run the command again.")


if __name__ == "__main__":
    unittest.main()
