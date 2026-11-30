import os
from dataclasses import dataclass
from pathlib import Path
import yaml
from bank_app.exceptions import ConfigurationError


@dataclass(frozen=True, slots=True)
class BankConfig:
    default_currency: str
    allowed_operations: tuple[str, ...]


def get_default_currency() -> str:
    return os.getenv("BANK_CURRENCY", "UAH")


def load_bank_config(path: Path) -> BankConfig:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, yaml.YAMLError) as error:
        raise ConfigurationError(f"Cannot load config: {path}") from error

    if not isinstance(raw, dict) or "allowed_operations" not in raw:
        raise ConfigurationError("Invalid config structure")

    currency = str(raw.get("default_currency", get_default_currency()))
    ops = tuple(str(op) for op in raw["allowed_operations"])
    if not ops:
        raise ConfigurationError("allowed_operations cannot be empty")
    return BankConfig(default_currency=currency, allowed_operations=ops)