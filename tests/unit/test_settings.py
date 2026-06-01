"""Tests for the Settings model."""

from __future__ import annotations

from nspd_mcp.settings import Settings


class TestSettingsDefaults:
    """Settings should have sensible defaults."""

    def test_default_timeout(self) -> None:
        settings = Settings()
        assert settings.client_timeout == 30

    def test_default_retries(self) -> None:
        settings = Settings()
        assert settings.client_retries == 5

    def test_default_cache_path(self) -> None:
        settings = Settings()
        assert settings.cache_path == "./.nspd_cache"

    def test_default_cache_ttl(self) -> None:
        settings = Settings()
        assert settings.cache_ttl == 86400

    def test_default_proxy(self) -> None:
        settings = Settings()
        assert settings.proxy is None

    def test_env_prefix(self) -> None:
        assert Settings.model_config["env_prefix"] == "PYNSPD_"


class TestSettingsStaleCache:
    """Stale cache settings."""

    def test_default_stale_ttl(self) -> None:
        settings = Settings()
        assert settings.stale_cache_ttl == 604800


class TestSettingsEnvOverride:
    """Settings should respect environment variables."""

    def test_timeout_override(self, monkeypatch) -> None:
        monkeypatch.setenv("PYNSPD_CLIENT_TIMEOUT", "60")
        settings = Settings()
        assert settings.client_timeout == 60

    def test_retries_override(self, monkeypatch) -> None:
        monkeypatch.setenv("PYNSPD_CLIENT_RETRIES", "10")
        settings = Settings()
        assert settings.client_retries == 10

    def test_proxy_override(self, monkeypatch) -> None:
        monkeypatch.setenv("PYNSPD_PROXY", "http://proxy:8080")
        settings = Settings()
        assert settings.proxy == "http://proxy:8080"


class TestSettings:
    """Setting defaults and overrides."""

    def test_default_iterative_max_calls(self) -> None:
        settings = Settings()
        assert settings.iterative_max_calls == 50

    def test_default_iterative_max_levels(self) -> None:
        settings = Settings()
        assert settings.iterative_max_levels == 3

    def test_iterative_override(self, monkeypatch) -> None:
        monkeypatch.setenv("PYNSPD_ITERATIVE_MAX_CALLS", "100")
        monkeypatch.setenv("PYNSPD_ITERATIVE_MAX_LEVELS", "5")
        settings = Settings()
        assert settings.iterative_max_calls == 100
        assert settings.iterative_max_levels == 5

    def test_default_logging(self) -> None:
        settings = Settings()
        assert settings.log_format == "json"
        assert settings.log_level == "INFO"

    def test_logging_override(self, monkeypatch) -> None:
        monkeypatch.setenv("PYNSPD_LOG_FORMAT", "console")
        monkeypatch.setenv("PYNSPD_LOG_LEVEL", "DEBUG")
        settings = Settings()
        assert settings.log_format == "console"
        assert settings.log_level == "DEBUG"

    def test_default_transport(self) -> None:
        settings = Settings()
        assert settings.transport == "stdio"
