"""Server settings, read once from the environment (prefix DEVHUB_) and validated at start."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_VERSION = "0.2.0"
# The oldest plugin (CLI and skill) this server still serves correctly.
MIN_PLUGIN_VERSION = "0.2.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEVHUB_", extra="ignore")

    database_url: str = Field(description="postgresql+asyncpg:// URL of the database")
    public_url: str = "http://localhost:8080"
    data_dir: Path = Path("/data")
    max_file_bytes: int = 100 * 1024 * 1024
    max_build_file_bytes: int = 2 * 1024 * 1024 * 1024
    max_run_file_bytes: int = 500 * 1024 * 1024
    max_request_bytes: int = 4 * 1024 * 1024 * 1024  # one multipart upload in total
    text_max_bytes: int = 2 * 1024 * 1024
    mcp_inline_max_bytes: int = 1024 * 1024
    mcp_call_max_bytes: int = 5 * 1024 * 1024
    session_days: int = 14
    login_max_failures: int = 5
    login_window_seconds: int = 300
    log_level: str = "INFO"
    # Remote object storage (plan 002). Kept as plain values and checked by modules/storage/remote_config.py,
    # so a wrong remote is reported as "down" and files stay local instead of stopping the server.
    environment: str = "prod"  # object keys are <s3_key_prefix>/<environment>/...: one bucket, many environments
    storage_remote: str = ""  # "" = files stay on this disk; "s3" = any S3-compatible service
    storage_remote_name: str = "r2-main"
    s3_endpoint_url: str = ""
    s3_region: str = "auto"
    s3_bucket: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: SecretStr = SecretStr("")
    s3_key_prefix: str = "devhub"
    storage_cache_max_gb: str = "10"
    storage_min_upload_mbps: str = "2"

    @property
    def base_url(self) -> str:
        """The exact origin users open, without a trailing slash: the OAuth issuer and the start of every link."""
        return self.public_url.rstrip("/")

    @property
    def mcp_resource(self) -> str:
        """The OAuth resource device tokens are issued for (RFC 8707)."""
        return f"{self.base_url}/mcp"

    @property
    def secure_cookies(self) -> bool:
        return self.public_url.startswith("https://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
