import csv
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from bank_app.exceptions import DataValidationError
from bank_app.models import Account, Money


def read_accounts_csv(path: Path) -> Iterator[Account]:
    with path.open("r", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            try:
                number = int(row["number"])
                balance = float(row["balance"])
            except (KeyError, TypeError, ValueError) as error:
                raise DataValidationError("Invalid numeric field in CSV", field="number/balance") from error
            yield Account(
                number=number,
                client=(row.get("client") or "").strip(),
                balance=Money(balance, row.get("currency", "UAH")),
            )


def export_accounts_json(accounts: Iterable[Account], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    count = 0
    try:
        data = []
        for acc in accounts:
            data.append(acc.to_dict())
            count += 1
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return count