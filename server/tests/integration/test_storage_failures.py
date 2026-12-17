"""Storage failure cases from the plan 002 review: provider error codes at the API, an object deleted outside
the hub, the cache with an unusable remote, a full disk while restoring."""

import hashlib

import pytest

from app.modules.storage.background import cache_once
from app.shared.ports import ObjectStoreError
from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push_run, standard_project
from tests.integration.storage_support import BUCKET, SwitchableStore, all_keys, sdk
from tests.integration.test_storage_remote import MSI, rows


@pytest.mark.parametrize(
    "code", ["InternalError", "ServiceUnavailable", "SlowDown", "AccessDenied", "InvalidAccessKeyId", "NoSuchBucket"]
)
async def test_provider_errors_never_fail_an_upload(switch_hub: Hub, switch: SwitchableStore, code: str) -> None:
    def refuse(*_: object) -> None:
        raise ObjectStoreError(code, "refused by the provider", retryable=code in {"InternalError", "SlowDown"})

    switch.inner.put_object_file = refuse  # type: ignore[method-assign]
    _, dev, test, _, _ = await standard_project(switch_hub)
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    assert (await push_run(test, "bench", "1.0.0", {"bench.log": b"ERROR x\n"})).status_code == 201
    stored = await rows(switch_hub)
    assert {r[1] for r in stored} == {"local"} and all(code in (r[3] or "") for r in stored)
    assert (await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")).content == MSI


async def test_an_object_deleted_outside_the_hub_is_uploaded_again(switch_hub: Hub, s3_endpoint: str) -> None:
    _, dev, _, _, _ = await standard_project(switch_hub)
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    key = next(k for k in all_keys(s3_endpoint) if hashlib.sha256(MSI).hexdigest() in k)
    sdk(s3_endpoint).delete_object(Bucket=BUCKET, Key=key)
    assert (await publish(dev, "1.0.1", {"SampleSetup.msi": MSI})).status_code == 201  # same bytes again
    assert key in all_keys(s3_endpoint)


async def test_no_eviction_while_the_remote_cannot_serve_copies_back(switch_hub: Hub, switch: SwitchableStore) -> None:
    _, dev, _, _, _ = await standard_project(switch_hub)
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    storage = switch_hub.app.state.ctx.storage
    storage.guard.down = True
    assert await cache_once(storage) == 0
    storage.guard.down = False
    assert await cache_once(storage) == 1


async def test_a_full_disk_while_restoring_is_storage_failed_not_a_remote_outage(
    switch_hub: Hub, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, dev, test, _, _ = await standard_project(switch_hub)
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    storage = switch_hub.app.state.ctx.storage
    assert await cache_once(storage) == 1

    def full(*_: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(storage.local, "temp_path", full)
    answer = await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")
    assert answer.status_code == 500 and answer.json()["error"]["code"] == "storage_failed"
    assert storage.guard.state == "up"
