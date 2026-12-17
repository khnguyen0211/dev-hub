"""Remote storage test support (plan 002): an S3 server in the process (moto), a switchable store and hubs that
use them. conftest.py imports the fixtures, so tests ask for them by name."""

import logging
import socket
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import boto3
import pytest
from moto.server import ThreadedMotoServer
from pydantic import SecretStr

from app.config import Settings
from app.infra.object_store_s3 import S3ObjectStore
from app.main import build_context, create_app
from app.shared.ports import ObjectInfo, ObjectStoreError
from tests.integration.conftest import Hub

BUCKET = "test-bucket"
logging.getLogger("werkzeug").setLevel(logging.WARNING)
FAKE_KEY_ID = "test-key-id-AKIAEXAMPLE"
FAKE_SECRET = "test-secret-do-not-log-4f1c9a"  # AC-8: must never appear in a log line or an answer


@pytest.fixture(scope="session")
def s3_endpoint() -> Iterator[str]:
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
    server.start()
    host, port = server.get_host_and_port()
    yield f"http://{host}:{port}"
    server.stop()


def sdk(endpoint: str) -> Any:
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="us-east-1",
        aws_access_key_id=FAKE_KEY_ID,
        aws_secret_access_key=FAKE_SECRET,
    )


@pytest.fixture
def bucket(s3_endpoint: str) -> Iterator[str]:
    """A fresh, empty bucket per test."""
    client = sdk(s3_endpoint)
    client.create_bucket(Bucket=BUCKET)
    yield BUCKET
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=BUCKET):
        for item in page.get("Contents", []):
            client.delete_object(Bucket=BUCKET, Key=item["Key"])
    for upload in client.list_multipart_uploads(Bucket=BUCKET).get("Uploads", []):
        client.abort_multipart_upload(Bucket=BUCKET, Key=upload["Key"], UploadId=upload["UploadId"])
    client.delete_bucket(Bucket=BUCKET)


def closed_port() -> str:
    """An http endpoint nothing listens on (connection refused at once)."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def remote_settings(base: Settings, endpoint: str, **extra: object) -> Settings:
    return base.model_copy(
        update={
            "storage_remote": "s3",
            "storage_remote_name": "test-remote",
            "s3_endpoint_url": endpoint,
            "s3_region": "us-east-1",
            "s3_bucket": BUCKET,
            "s3_access_key_id": FAKE_KEY_ID,
            "s3_secret_access_key": SecretStr(FAKE_SECRET),
            "environment": "test",
            **extra,
        }
    )


def all_keys(endpoint: str) -> list[str]:
    page = sdk(endpoint).list_objects_v2(Bucket=BUCKET)
    return sorted(item["Key"] for item in page.get("Contents", []))


class SwitchableStore:
    """Wraps the real adapter; `offline` makes every call fail, `broken` raises a non-store error (a bug)."""

    kind = "s3"

    def __init__(self, inner: S3ObjectStore) -> None:
        self.inner = inner
        self.offline = False
        self.broken = False

    def _gate(self) -> None:
        if self.broken:
            raise RuntimeError("bug in the adapter")
        if self.offline:
            raise ObjectStoreError("EndpointConnectionError", "no route", retryable=True)

    def put_object_file(self, key: str, path: Path, sha256: str, size: int, deadline: float) -> None:
        self._gate()
        self.inner.put_object_file(key, path, sha256, size, deadline)

    def head_object_info(self, key: str) -> ObjectInfo | None:
        self._gate()
        return self.inner.head_object_info(key)

    def get_object_file(self, key: str, target: Path, deadline: float) -> None:
        self._gate()
        self.inner.get_object_file(key, target, deadline)

    def probe_bucket(self) -> None:
        self._gate()
        self.inner.probe_bucket()


async def hub_for(settings: Settings, remote: object | None = None) -> AsyncIterator[Hub]:
    application = create_app(build_context(settings, remote=remote))  # type: ignore[arg-type]
    yield Hub(application)
    await application.state.ctx.db.dispose()


@pytest.fixture
async def remote_hub(settings: Settings, s3_endpoint: str, bucket: str) -> AsyncIterator[Hub]:
    async for hub in hub_for(remote_settings(settings, s3_endpoint)):
        yield hub


@pytest.fixture
def switch(s3_endpoint: str) -> SwitchableStore:
    return SwitchableStore(S3ObjectStore(s3_endpoint, "us-east-1", BUCKET, FAKE_KEY_ID, FAKE_SECRET))


@pytest.fixture
async def switch_hub(settings: Settings, s3_endpoint: str, bucket: str, switch: SwitchableStore) -> AsyncIterator[Hub]:
    async for hub in hub_for(remote_settings(settings, s3_endpoint, storage_cache_max_gb="0.0000001"), switch):
        yield hub
