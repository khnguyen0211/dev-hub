"""Remote storage settings (plan 002 D8): a wrong value is a ConfigProblem, never a start failure."""

from app.config import Settings
from app.modules.storage.remote_config import ConfigProblem, RemoteConfig, key_root, read_remote, read_tuning

R2 = {
    "storage_remote": "s3",
    "s3_endpoint_url": "https://0123456789abcdef.r2.cloudflarestorage.com",
    "s3_bucket": "dev-hub-server-bucket",
    "s3_access_key_id": "test-key-id",
    "s3_secret_access_key": "test-secret-value",
}


def settings(**values: object) -> Settings:
    return Settings(database_url="postgresql+asyncpg://x/y", **values)  # type: ignore[arg-type]


def test_empty_remote_means_local_only() -> None:
    assert read_remote(settings()) is None


def test_r2_sample_is_read_with_environment_in_the_key_root() -> None:
    config = read_remote(settings(**R2, environment="stg"))
    assert isinstance(config, RemoteConfig)
    assert config.endpoint_url == R2["s3_endpoint_url"]
    assert config.region == "auto"
    assert config.key_root == "devhub/stg"


def test_aws_has_no_endpoint() -> None:
    config = read_remote(settings(**{**R2, "s3_endpoint_url": "", "s3_region": "ap-southeast-1"}))
    assert isinstance(config, RemoteConfig) and config.endpoint_url is None


def test_plain_http_only_for_a_local_test_server() -> None:
    remote = settings(**{**R2, "s3_endpoint_url": "http://storage.example.com"})
    assert read_remote(remote) == ConfigProblem("s3_endpoint_url")
    assert isinstance(read_remote(settings(**{**R2, "s3_endpoint_url": "http://127.0.0.1:9000"})), RemoteConfig)
    assert read_remote(settings(**{**R2, "s3_endpoint_url": "https://x.example.com/path"})) == ConfigProblem(
        "s3_endpoint_url"
    )


def test_missing_or_wrong_fields_name_the_field() -> None:
    assert read_remote(settings(**{**R2, "s3_secret_access_key": ""})) == ConfigProblem("s3_secret_access_key")
    assert read_remote(settings(**{**R2, "s3_bucket": " "})) == ConfigProblem("s3_bucket")
    assert read_remote(settings(**{**R2, "storage_remote": "azure"})) == ConfigProblem("storage_remote")
    assert read_remote(settings(**{**R2, "storage_remote_name": "local"})) == ConfigProblem("storage_remote_name")
    assert read_remote(settings(**{**R2, "environment": "Prod!"})) == ConfigProblem("environment")
    assert read_remote(settings(**{**R2, "s3_key_prefix": "../x"})) == ConfigProblem("s3_key_prefix")
    assert ConfigProblem("s3_bucket").message == "config: s3_bucket"


def test_secret_is_not_in_the_settings_repr() -> None:
    assert "test-secret-value" not in repr(settings(**R2))


def test_tuning_falls_back_to_defaults_and_reports() -> None:
    tuning = read_tuning(settings(storage_cache_max_gb="lots", storage_min_upload_mbps="-1"))
    assert tuning.cache_max_bytes == 10 * 1024**3
    assert tuning.min_upload_bytes_per_second == 2 * 1024**2
    assert tuning.problems == ("config: storage_cache_max_gb", "config: storage_min_upload_mbps")
    assert read_tuning(settings(storage_cache_max_gb="0.5")).cache_max_bytes == 512 * 1024**2


def test_key_root_without_a_valid_remote() -> None:
    assert key_root(settings(environment="dev")) == "devhub/dev"
    assert key_root(settings(s3_key_prefix="bad prefix")) == "devhub/prod"
