from unittest.mock import Mock
import pytest
from bank_app.exceptions import AccountNotFoundError, InsufficientFundsError
from bank_app.models import Money
from bank_app.services import AccountRepository, BankService, Notifier


def test_deposit_updates_balance_and_notifies(bank_service: BankService, mock_notifier: Mock) -> None:
    new_balance = bank_service.deposit(1, Money(250.0))
    assert new_balance.amount == pytest.approx(1250.0)
    mock_notifier.send.assert_called_once_with("Alice", "Deposited 250.00 UAH")


def test_withdraw_updates_balance_and_notifies(bank_service: BankService, mock_notifier: Mock) -> None:
    new_balance = bank_service.withdraw(2, Money(100.5))
    assert new_balance.amount == pytest.approx(400.0)
    mock_notifier.send.assert_called_once_with("Bob", "Withdrew 100.50 UAH")


def test_withdraw_failure_does_not_send_notification(
    bank_service: BankService, mock_notifier: Mock
) -> None:
    with pytest.raises(InsufficientFundsError):
        bank_service.withdraw(2, Money(999.0))
    mock_notifier.send.assert_not_called()


def test_find_missing_account_raises(bank_service: BankService) -> None:
    with pytest.raises(AccountNotFoundError, match="#999"):
        bank_service.check_balance(999)


def test_calculate_total_funds_and_currency_filter(bank_service: BankService, account_factory) -> None:
    bank_service.register(account_factory(number=3, client="USD Client", balance=100.0, currency="USD"))
    total_uah = bank_service.calculate_total_funds("UAH")
    assert total_uah.amount == pytest.approx(1500.5)


def test_repository_mock_return_value_and_notifier_side_effect(account_factory) -> None:
    mock_repo = Mock(spec=AccountRepository)
    mock_repo.get.return_value = account_factory(number=10, client="Taras", balance=300.0)

    failing_notifier = Mock(spec=Notifier)
    failing_notifier.send.side_effect = ConnectionError("SMTP server down")

    service = BankService(repository=mock_repo, notifier=failing_notifier)
    with pytest.raises(ConnectionError, match="SMTP"):
        service.deposit(10, Money(50.0))

    mock_repo.get.assert_called_once_with(10)
    failing_notifier.send.assert_called_once()