"""Tests of the storage boundary checks: each rule fails on a violating file and passes where it is allowed."""

import tempfile
import unittest
from pathlib import Path

from checks import storage_checks as sc


class StorageFileTest(unittest.TestCase):
    def test_sdk_import_only_in_the_adapter(self) -> None:
        source = "import boto3\nfrom botocore.exceptions import ClientError\nfrom s3transfer import manager\n"
        self.assertEqual(sc.check_storage_file("server/app/infra/object_store_s3.py", source), [])
        problems = sc.check_storage_file("server/app/modules/files/service.py", source)
        self.assertEqual(len(problems), 3)
        self.assertIn("only server/app/infra/object_store_s3.py", problems[0])

    def test_remote_methods_only_from_the_guard(self) -> None:
        source = "async def f(remote):\n    await remote.put_object_file('k', p, 's', 1, 0.0)\n    remote.probe_bucket()\n"
        self.assertEqual(sc.check_storage_file("server/app/modules/storage/remote_guard.py", source), [])
        problems = sc.check_storage_file("server/app/modules/storage/service.py", source)
        self.assertEqual([p.split(" ")[0] for p in problems],
                         ["server/app/modules/storage/service.py:2", "server/app/modules/storage/service.py:3"])

    def test_local_store_only_through_the_storage_module(self) -> None:
        source = "from app.infra.blob_storage import LocalBlobStorage\n"
        self.assertEqual(sc.check_storage_file("server/app/main.py", source), [])
        self.assertEqual(sc.check_storage_file("server/app/modules/storage/service.py", source), [])
        self.assertEqual(len(sc.check_storage_file("server/app/modules/runs/service.py", source)), 1)
        self.assertEqual(len(sc.check_storage_file("server/app/api/routes/files.py", "import app.infra.blob_storage\n")), 1)

    def test_unrelated_code_passes(self) -> None:
        source = "import hashlib\nfrom app.modules.storage.service import StorageService\nx.head(1)\n"
        self.assertEqual(sc.check_storage_file("server/app/modules/runs/service.py", source), [])


class StorageTreeTest(unittest.TestCase):
    def test_tree_is_scanned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "server" / "app" / "modules" / "runs" / "service.py"
            bad.parent.mkdir(parents=True)
            bad.write_text("import boto3\n", encoding="utf-8")
            self.assertEqual(len(sc.check_storage(Path(tmp))), 1)


if __name__ == "__main__":
    unittest.main()
