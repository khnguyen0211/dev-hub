"""Storage status answer of GET /api/v1/storage (plan 002, tech design D4). Owner only; counts, no names."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LocalStorageOut(BaseModel):
    files: int = Field(description="Files kept only on the server's disk (no remote, or waiting for it)")
    bytes: int = Field(description="Size of those files")
    free_bytes: int = Field(description="Free space on the server's data disk")
    cache_bytes: int = Field(description="Local copies of files the remote store holds")
    cache_max_bytes: int = Field(description="Budget of those copies; the least recently read go first")


class RemoteStorageOut(BaseModel):
    name: str | None = Field(description="Label of the configured remote (DEVHUB_STORAGE_REMOTE_NAME)")
    kind: str | None = Field(description='"s3" (any S3-compatible service), or null without a remote')
    state: Literal["disabled", "up", "down"]
    stored: int = Field(description="Files with a verified copy in the remote store")
    waiting: int = Field(description="Files kept on the disk until the remote takes them")
    failing: int = Field(description="Waiting files whose last try to reach the remote failed")
    last_success_at: datetime | None = Field(description="Last successful call to the remote since the start")
    last_error: str | None = Field(description="Last failure: operation and provider code; never a secret")


class StorageStatusOut(BaseModel):
    local: LocalStorageOut
    remote: RemoteStorageOut
