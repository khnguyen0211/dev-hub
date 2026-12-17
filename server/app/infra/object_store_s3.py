"""S3-compatible object store (Cloudflare R2, AWS S3, MinIO, Backblaze B2): the only file that uses the SDK.

Every call blocks and runs in a worker thread (RemoteGuard). Every exception the SDK or the disk raises is
turned into one ObjectStoreError whose text carries no URL or credential (tech design D2, D6).
Settings that matter for R2 (researched 2026-12-17, plan 002 D10.2): checksums only when an operation needs
them (boto3 >= 1.36 sends them by default; S3-compatible services may refuse them), parts of one size.
"""

import logging
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.shared.ports import ObjectInfo, ObjectStoreError

PART_BYTES = 16 * 1024 * 1024  # R2: parts of equal size, at least 5 MiB; 16 MiB keeps memory per upload small
READ_CHUNK = 1024 * 1024
URL = re.compile(r"https?://\S+")
NOT_FOUND = {"404", "NoSuchKey", "NotFound"}
NOT_RETRYABLE = {
    "AccessDenied",
    "InvalidAccessKeyId",
    "SignatureDoesNotMatch",
    "NoSuchBucket",
    "InvalidBucketName",
    "AuthorizationHeaderMalformed",
    "InvalidArgument",
    "403",
    "400",
}

for noisy in ("botocore", "boto3", "s3transfer", "urllib3"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


class S3ObjectStore:
    kind = "s3"

    def __init__(self, endpoint_url: str | None, region: str, bucket: str, access_key_id: str, secret: str) -> None:
        self.bucket = bucket
        self._hidden = tuple(v for v in (access_key_id, secret) if v)  # never in an error text
        self._client: Any = boto3.session.Session().client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret,
            config=Config(
                connect_timeout=5,
                read_timeout=60,
                retries={"mode": "standard", "total_max_attempts": 2},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                s3={"addressing_style": "path" if endpoint_url else "virtual"},
            ),
        )

    def put_object_file(self, key: str, path: Path, sha256: str, size: int, deadline: float) -> None:
        _guarded(lambda: self._put(key, path, sha256, size, deadline), self._hidden)

    def head_object_info(self, key: str) -> ObjectInfo | None:
        return _guarded(lambda: self._head(key), self._hidden)

    def get_object_file(self, key: str, target: Path, deadline: float) -> None:
        _guarded(lambda: self._get(key, target, deadline), self._hidden)

    def probe_bucket(self) -> None:
        # Listing is part of an "Object Read & Write" R2 token; HeadBucket may need more rights.
        _guarded(lambda: self._client.list_objects_v2(Bucket=self.bucket, MaxKeys=1), self._hidden)

    def _put(self, key: str, path: Path, sha256: str, size: int, deadline: float) -> None:
        _check(deadline)
        meta = {"sha256": sha256}
        if size <= PART_BYTES:
            with path.open("rb") as body:
                self._client.put_object(Bucket=self.bucket, Key=key, Body=body, ContentLength=size, Metadata=meta)
            return
        upload_id = self._client.create_multipart_upload(Bucket=self.bucket, Key=key, Metadata=meta)["UploadId"]
        try:
            parts = []
            with path.open("rb") as source:
                number = 1
                while chunk := source.read(PART_BYTES):
                    _check(deadline)
                    answer = self._client.upload_part(
                        Bucket=self.bucket, Key=key, UploadId=upload_id, PartNumber=number, Body=chunk
                    )
                    parts.append({"ETag": answer["ETag"], "PartNumber": number})
                    number += 1
            _check(deadline)
            self._client.complete_multipart_upload(
                Bucket=self.bucket, Key=key, UploadId=upload_id, MultipartUpload={"Parts": parts}
            )
        except BaseException:
            self._abort(key, upload_id)
            raise

    def _abort(self, key: str, upload_id: str) -> None:
        try:
            self._client.abort_multipart_upload(Bucket=self.bucket, Key=key, UploadId=upload_id)
        except Exception:  # the bucket's lifecycle default removes it after 7 days anyway
            logging.getLogger("devhub.storage").warning("could not abort an unfinished multipart upload")

    def _head(self, key: str) -> ObjectInfo | None:
        try:
            answer = self._client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            if _code(exc) in NOT_FOUND:
                return None
            raise
        return ObjectInfo(size=int(answer["ContentLength"]), sha256=(answer.get("Metadata") or {}).get("sha256"))

    def _get(self, key: str, target: Path, deadline: float) -> None:
        _check(deadline)
        body = self._client.get_object(Bucket=self.bucket, Key=key)["Body"]
        try:
            with target.open("wb") as out:
                while chunk := body.read(READ_CHUNK):
                    _check(deadline)
                    out.write(chunk)
        finally:
            body.close()


def _check(deadline: float) -> None:
    if time.monotonic() > deadline:
        raise ObjectStoreError("deadline", "the remote is slower than the accepted rate", retryable=True)


def _code(exc: ClientError) -> str:
    error = exc.response.get("Error") or {}
    return str(error.get("Code") or exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") or "ClientError")


def _clean(text: str, hidden: tuple[str, ...] = ()) -> str:
    for value in hidden:
        text = text.replace(value, "<redacted>")
    return URL.sub("<url>", text)[:200]


def _guarded[T](call: Callable[[], T], hidden: tuple[str, ...] = ()) -> T:
    """Runs one SDK call; anything it raises becomes an ObjectStoreError (never a URL or a key in the text)."""
    try:
        result: T = call()
        return result
    except ObjectStoreError:
        raise
    except ClientError as exc:
        code = _code(exc)
        raise ObjectStoreError(code, _clean(str(exc), hidden), retryable=code not in NOT_RETRYABLE) from None
    except BotoCoreError as exc:
        raise ObjectStoreError(type(exc).__name__, _clean(str(exc), hidden), retryable=True) from None
    except OSError as exc:
        text = _clean(f"{type(exc).__name__}: {exc.strerror or ''}", hidden)
        raise ObjectStoreError("local_io", text, retryable=True) from None
    except Exception as exc:
        raise ObjectStoreError(type(exc).__name__, _clean(str(exc), hidden), retryable=True) from None
