"""Tests for environment-based configuration."""

import pytest

from bank_account_service.config import Settings


def test_default_settings() -> None:
    """Verify default configuration values."""
    settings = Settings()
    assert settings.app_env in {"development", "test", "production"}
    assert settings.log_level == "INFO"


def test_settings_override_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify environment variables override defaults."""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    settings = Settings()
    assert settings.app_env == "production"
    assert settings.log_level == "DEBUG"
