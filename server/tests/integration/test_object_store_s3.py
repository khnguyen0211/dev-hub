"""The S3 adapter against an S3 server in the process (plan 002 T4, D10.2, D10.6)."""

import hashlib
import os
import time
from pathlib import Path

import pytest

from app.infra import object_store_s3
from app.infra.object_store_s3 import S3ObjectStore
from app.shared.ports import ObjectStoreError
from tests.integration.storage_support import BUCKET, FAKE_KEY_ID, FAKE_SECRET, closed_port, sdk


def store(endpoint: str, name: str = BUCKET) -> S3ObjectStore:
    return S3ObjectStore(endpoint, "us-east-1", name, FAKE_KEY_ID, FAKE_SECRET)


def file_of(tmp_path: Path, size: int) -> tuple[Path, str]:
    path = tmp_path / f"blob-{size}"
    path.write_bytes(os.urandom(size))
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def later() -> float:
    return time.monotonic() + 60


def test_put_head_get_round_trip(s3_endpoint: str, bucket: str, tmp_path: Path) -> None:
    path, sha = file_of(tmp_path, 1000)
    s3 = store(s3_endpoint)
    s3.put_object_file("p/k", path, sha, 1000, later())
    info = s3.head_object_info("p/k")
    assert info is not None and (info.size, info.sha256) == (1000, sha)
    target = tmp_path / "back"
    s3.get_object_file("p/k", target, later())
    assert target.read_bytes() == path.read_bytes()
    assert s3.head_object_info("p/missing") is None
    s3.probe_bucket()


def test_multipart_upload_of_a_file_over_one_part(
    s3_endpoint: str, bucket: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(object_store_s3, "PART_BYTES", 5 * 1024 * 1024)  # S3 minimum part, keeps the test fast
    size = 12 * 1024 * 1024 + 17  # three parts, the last one short
    path, sha = file_of(tmp_path, size)
    s3 = store(s3_endpoint)
    s3.put_object_file("p/big", path, sha, size, later())
    info = s3.head_object_info("p/big")
    assert info is not None and (info.size, info.sha256) == (size, sha)


def test_a_passed_deadline_stops_and_aborts_the_multipart_upload(
    s3_endpoint: str, bucket: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(object_store_s3, "PART_BYTES", 5 * 1024 * 1024)
    path, sha = file_of(tmp_path, 11 * 1024 * 1024)
    s3 = store(s3_endpoint)
    calls = {"n": 0}
    real = object_store_s3._check

    def check_then_expire(deadline: float) -> None:  # passes for the first part, then the deadline is over
        calls["n"] += 1
        real(deadline if calls["n"] <= 2 else time.monotonic() - 1)

    monkeypatch.setattr(object_store_s3, "_check", check_then_expire)
    with pytest.raises(ObjectStoreError) as raised:
        s3.put_object_file("p/slow", path, sha, path.stat().st_size, later())
    assert raised.value.code == "deadline" and raised.value.retryable
    assert sdk(s3_endpoint).list_multipart_uploads(Bucket=BUCKET).get("Uploads", []) == []
    assert s3.head_object_info("p/slow") is None


def test_a_missing_bucket_is_not_retryable(s3_endpoint: str, tmp_path: Path) -> None:
    path, sha = file_of(tmp_path, 10)
    with pytest.raises(ObjectStoreError) as raised:
        store(s3_endpoint, "no-such-bucket").put_object_file("k", path, sha, 10, later())
    assert raised.value.code == "NoSuchBucket" and not raised.value.retryable


def test_a_stopped_server_is_retryable_and_the_text_has_no_url(tmp_path: Path) -> None:
    path, sha = file_of(tmp_path, 10)
    endpoint = closed_port()
    for call in (
        lambda s: s.put_object_file("k", path, sha, 10, later()),
        lambda s: s.head_object_info("k"),
        lambda s: s.get_object_file("k", tmp_path / "t", later()),
        lambda s: s.probe_bucket(),
    ):
        with pytest.raises(ObjectStoreError) as raised:  # nothing but ObjectStoreError escapes
            call(store(endpoint))
        assert raised.value.retryable
        assert "127.0.0.1" not in str(raised.value) and FAKE_SECRET not in str(raised.value)


def test_a_missing_local_file_is_an_object_store_error(s3_endpoint: str, bucket: str, tmp_path: Path) -> None:
    with pytest.raises(ObjectStoreError) as raised:
        store(s3_endpoint).put_object_file("k", tmp_path / "gone", "a" * 64, 10, later())
    assert raised.value.code == "local_io"


def test_provider_error_text_never_carries_the_keys(s3_endpoint: str, bucket: str, tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from botocore.exceptions import ClientError

    s3 = store(s3_endpoint)

    def refuse(**_: object) -> None:
        raise ClientError(
            {"Error": {"Code": "SignatureDoesNotMatch", "Message": f"key {FAKE_KEY_ID} secret {FAKE_SECRET}"}},
            "PutObject",
        )

    monkeypatch.setattr(s3._client, "put_object", refuse)
    path, sha = file_of(tmp_path, 10)
    with pytest.raises(ObjectStoreError) as raised:
        s3.put_object_file("k", path, sha, 10, later())
    assert raised.value.code == "SignatureDoesNotMatch" and not raised.value.retryable
    assert FAKE_KEY_ID not in str(raised.value) and FAKE_SECRET not in str(raised.value)
