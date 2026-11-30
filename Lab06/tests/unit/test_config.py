from pathlib import Path
import pytest
from bank_app.config import get_default_currency, load_bank_config
from bank_app.exceptions import ConfigurationError


def test_default_currency_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BANK_CURRENCY", "EUR")
    assert get_default_currency() == "EUR"


def test_default_currency_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BANK_CURRENCY", raising=False)
    assert get_default_currency() == "UAH"


def test_load_valid_yaml_config(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "default_currency: USD\nallowed_operations:\n  - deposit\n  - withdraw\n",
        encoding="utf-8",
    )
    cfg = load_bank_config(cfg_file)
    assert cfg.default_currency == "USD"
    assert cfg.allowed_operations == ("deposit", "withdraw")


def test_load_missing_or_invalid_config(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError):
        load_bank_config(tmp_path / "missing.yaml")

    bad_cfg = tmp_path / "bad.yaml"
    bad_cfg.write_text("allowed_operations: []\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="empty"):
        load_bank_config(bad_cfg)