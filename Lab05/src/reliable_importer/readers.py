import csv
import random
from collections.abc import Iterator
from pathlib import Path
from reliable_importer.exceptions import DataImportError


def read_csv_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            for line_number, row in enumerate(reader, start=2):
                yield line_number, row
    except OSError as error:
        raise DataImportError(f"Cannot read input file: {path}") from error


def create_sample_csv(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        ["account_number", "client", "balance", "operation", "amount"],
        ["1001", "Alice Koval", "2500.00", "deposit", "500.00"],
        ["1002", "Bob Melnyk", "1200.00", "withdraw", "400.00"],
        ["1003", "Charlie Bondar", "300.00", "withdraw", "800.00"],     # invalid: negative final balance
        ["1004", "", "1500.00", "deposit", "200.00"],                   # invalid: empty client
        ["abc", "Diana Novak", "4000.00", "deposit", "100.00"],         # invalid: non-numeric account
        ["1006", "Eve Shevchenko", "5000.00", "transfer", "100.00"],    # invalid: unknown operation
        ["1007", "Taras Boyko", "3200.50", "deposit", "1000.00"],
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(rows)


def generate_csv_dataset(path: Path, valid_count: int, invalid_count: int = 0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clients = ("Alice", "Bob", "Charlie", "Diana", "Eve", "Taras")
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["account_number", "client", "balance", "operation", "amount"])
        for i in range(1, valid_count + 1):
            balance = round(random.uniform(600.0, 20000.0), 2)
            op = random.choice(("deposit", "withdraw"))
            amount = round(random.uniform(10.0, 500.0), 2)
            writer.writerow([i, random.choice(clients), balance, op, amount])
        for j in range(1, invalid_count + 1):
            writer.writerow([valid_count + j, "BrokenClient", "not_a_number", "deposit", "100"])