import json
from pathlib import Path
from unittest.mock import Mock
import pytest
from bank_app.exceptions import DataValidationError
from bank_app.io_handlers import export_accounts_json, read_accounts_csv
from bank_app.models import Money
from bank_app.services import BankService, InMemoryAccountRepository, Notifier


@pytest.mark.integration
def test_csv_import_operations_and_json_export(tmp_path: Path) -> None:
    csv_file = tmp_path / "accounts.csv"
    csv_file.write_text(
        "number,client,balance,currency\n"
        "1,Alice,1000.0,UAH\n"
        "2,Bob,500.0,UAH\n",
        encoding="utf-8",
    )

    repo = InMemoryAccountRepository()
    notifier = Mock(spec=Notifier)
    service = BankService(repo, notifier)

    for acc in read_accounts_csv(csv_file):
        service.register(acc)

    service.deposit(1, Money(200.0, "UAH"))
    service.withdraw(2, Money(150.0, "UAH"))

    output_json = tmp_path / "out.json"
    exported = export_accounts_json(repo.all(), output_json)

    assert exported == 2
    saved = json.loads(output_json.read_text(encoding="utf-8"))
    assert saved[0]["balance"] == pytest.approx(1200.0)
    assert saved[1]["balance"] == pytest.approx(350.0)


@pytest.mark.integration
def test_malformed_csv_raises_chained_validation_error(tmp_path: Path) -> None:
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("number,client,balance,currency\nabc,Alice,100,UAH\n", encoding="utf-8")

    with pytest.raises(DataValidationError) as exc_info:
        list(read_accounts_csv(bad_csv))

    assert isinstance(exc_info.value.__cause__, ValueError)


@pytest.mark.integration
def test_atomic_export_preserves_old_file_on_crash(tmp_path: Path) -> None:
    output_json = tmp_path / "accounts.json"
    output_json.write_text('[{"status": "old_valid"}]', encoding="utf-8")

    def crashing_stream():
        raise RuntimeError("Disk write interrupted")
        yield

    with pytest.raises(RuntimeError, match="interrupted"):
        export_accounts_json(crashing_stream(), output_json)

    assert output_json.read_text(encoding="utf-8") == '[{"status": "old_valid"}]'
    assert not output_json.with_suffix(".json.tmp").exists()