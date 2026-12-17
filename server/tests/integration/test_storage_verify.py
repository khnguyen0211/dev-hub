"""`storage verify` (plan 002 AC-6): after a bucket copy (rclone copy -M), missing, resized and re-hashed
objects in the new bucket are reported; a correct copy passes; nothing is changed."""

import hashlib

from app.config import Settings
from app.main import build_context
from tests.integration.helpers import publish, standard_project
from tests.integration.storage_support import BUCKET, all_keys, hub_for, remote_settings, sdk

NEW = "new-provider-bucket"


async def test_verify_reports_problems_in_the_copied_bucket(settings: Settings, s3_endpoint: str, bucket: str) -> None:
    async for hub in hub_for(remote_settings(settings, s3_endpoint)):
        _, dev, _, _, _ = await standard_project(hub)
        for version in ("1.0.0", "1.0.1", "1.0.2", "1.0.3"):
            assert (await publish(dev, version, {"a.msi": b"MZ" + version.encode() * 50})).status_code == 201
    client = sdk(s3_endpoint)
    client.create_bucket(Bucket=NEW)
    try:
        keys = all_keys(s3_endpoint)
        for key in keys:  # what `rclone copy -M` does: same keys, same metadata
            client.copy_object(Bucket=NEW, Key=key, CopySource={"Bucket": BUCKET, "Key": key}, MetadataDirective="COPY")
        new = build_context(remote_settings(settings, s3_endpoint, s3_bucket=NEW))
        assert await new.storage.verify_remote(deep=True) == (4, [])

        client.delete_object(Bucket=NEW, Key=keys[0])
        meta = client.head_object(Bucket=NEW, Key=keys[1])["Metadata"]
        client.put_object(Bucket=NEW, Key=keys[1], Body=b"short", Metadata=meta)
        client.put_object(
            Bucket=NEW,
            Key=keys[2],
            Body=client.get_object(Bucket=NEW, Key=keys[2])["Body"].read(),
            Metadata={"sha256": "0" * 64},
        )
        checked, problems = await new.storage.verify_remote(deep=False)
        assert checked == 4 and len(problems) == 3
        assert all("verify_mismatch" in p for p in problems)

        body = client.get_object(Bucket=NEW, Key=keys[3])["Body"].read()
        real_meta = client.head_object(Bucket=NEW, Key=keys[3])["Metadata"]
        client.put_object(Bucket=NEW, Key=keys[3], Body=b"X" * len(body), Metadata=real_meta)  # same size, sha meta
        assert len((await new.storage.verify_remote(deep=False))[1]) == 3  # head alone cannot see it
        deep = (await new.storage.verify_remote(deep=True))[1]
        assert len(deep) == 4 and any("content_mismatch" in p for p in deep)
        assert hashlib.sha256(body).hexdigest() in keys[3]
        await new.db.dispose()
    finally:
        for page in client.get_paginator("list_objects_v2").paginate(Bucket=NEW):
            for item in page.get("Contents", []):
                client.delete_object(Bucket=NEW, Key=item["Key"])
        client.delete_bucket(Bucket=NEW)
