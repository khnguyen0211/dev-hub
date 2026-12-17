"""Server settings, read once from the environment (prefix DEVHUB_) and validated at start."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_VERSION = "0.1.0"
# The oldest plugin (CLI and skill) this server still serves correctly.
MIN_PLUGIN_VERSION = "0.1.0"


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

    @property
    def secure_cookies(self) -> bool:
        return self.public_url.startswith("https://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
