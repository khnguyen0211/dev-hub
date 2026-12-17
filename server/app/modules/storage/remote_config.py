"""Reads the remote storage settings (tech design D8). Never raises: a wrong value becomes a ConfigProblem that
the status shows as `last_error = "config: <field>"` while files stay on the local disk."""

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from app.config import Settings

NAME = re.compile(r"^[a-z0-9-]{1,40}$")
ENVIRONMENT = re.compile(r"^[a-z0-9-]{1,20}$")
PREFIX = re.compile(r"^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}  # plain http only for a test server on this machine
DEFAULT_CACHE_GB, DEFAULT_MIN_MBPS = 10.0, 2.0


@dataclass(frozen=True, slots=True)
class RemoteConfig:
    name: str
    endpoint_url: str | None  # None = AWS S3 (the SDK picks the endpoint from the region)
    region: str
    bucket: str
    access_key_id: str
    secret_access_key: str
    key_root: str  # "<prefix>/<environment>"


@dataclass(frozen=True, slots=True)
class ConfigProblem:
    field: str  # the setting name without the DEVHUB_ prefix, lower case

    @property
    def message(self) -> str:
        return f"config: {self.field}"


@dataclass(frozen=True, slots=True)
class Tuning:
    cache_max_bytes: int
    min_upload_bytes_per_second: float
    problems: tuple[str, ...]


def read_remote(settings: Settings) -> RemoteConfig | ConfigProblem | None:
    """None when no remote is configured; a RemoteConfig; or the first wrong field."""
    kind = settings.storage_remote.strip().lower()
    if not kind:
        return None
    if kind != "s3":
        return ConfigProblem("storage_remote")
    name = settings.storage_remote_name.strip()
    if not NAME.match(name) or name in {"local", "remote"}:
        return ConfigProblem("storage_remote_name")
    if not ENVIRONMENT.match(settings.environment.strip()):
        return ConfigProblem("environment")
    endpoint = settings.s3_endpoint_url.strip()
    if endpoint and not _endpoint_ok(endpoint):
        return ConfigProblem("s3_endpoint_url")
    prefix = settings.s3_key_prefix.strip().strip("/")
    if not _prefix_ok(prefix):
        return ConfigProblem("s3_key_prefix")
    for field, value in (
        ("s3_region", settings.s3_region),
        ("s3_bucket", settings.s3_bucket),
        ("s3_access_key_id", settings.s3_access_key_id),
        ("s3_secret_access_key", settings.s3_secret_access_key.get_secret_value()),
    ):
        if not value.strip():
            return ConfigProblem(field)
    return RemoteConfig(
        name=name,
        endpoint_url=endpoint or None,
        region=settings.s3_region.strip(),
        bucket=settings.s3_bucket.strip(),
        access_key_id=settings.s3_access_key_id.strip(),
        secret_access_key=settings.s3_secret_access_key.get_secret_value().strip(),
        key_root=f"{prefix}/{settings.environment.strip()}",
    )


def key_root(settings: Settings) -> str:
    """`<prefix>/<environment>` with unsafe characters dropped (used when no valid remote is configured)."""
    prefix = settings.s3_key_prefix.strip().strip("/") or "devhub"
    env = settings.environment.strip() or "prod"
    return f"{prefix}/{env}" if _prefix_ok(prefix) and ENVIRONMENT.match(env) else "devhub/prod"


def read_tuning(settings: Settings) -> Tuning:
    """Cache budget and upload floor; a wrong value falls back to its default and is reported."""
    problems: list[str] = []
    cache_gb = _positive(settings.storage_cache_max_gb, DEFAULT_CACHE_GB, "storage_cache_max_gb", problems)
    mbps = _positive(settings.storage_min_upload_mbps, DEFAULT_MIN_MBPS, "storage_min_upload_mbps", problems)
    return Tuning(int(cache_gb * 1024**3), mbps * 1024**2, tuple(problems))


def _prefix_ok(prefix: str) -> bool:
    return bool(PREFIX.match(prefix)) and not {".", ".."} & set(prefix.split("/"))


def _endpoint_ok(url: str) -> bool:
    parsed = urlparse(url)
    if not parsed.hostname or parsed.path not in {"", "/"} or parsed.query or parsed.username:
        return False
    return parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in LOCAL_HOSTS)


def _positive(raw: str, default: float, field: str, problems: list[str]) -> float:
    try:
        value = float(raw)
    except ValueError:
        value = -1.0
    if value > 0:
        return value
    problems.append(f"config: {field}")
    return default
