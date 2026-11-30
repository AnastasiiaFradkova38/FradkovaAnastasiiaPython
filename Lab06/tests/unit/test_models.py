import pytest
from bank_app.exceptions import DataValidationError, InsufficientFundsError, InvalidAmountError
from bank_app.models import Account, Money


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        pytest.param(0.0, 0.0, id="zero_boundary"),
        pytest.param(0.01, 0.01, id="min_positive"),
        pytest.param(150.55, 150.55, id="normal"),
        pytest.param(999999.99, 999999.99, id="large"),
    ],
)
def test_money_valid_amounts(amount: float, expected: float) -> None:
    money = Money(amount, "UAH")
    assert money.amount == pytest.approx(expected)
    assert money.currency == "UAH"


def test_money_negative_rejected() -> None:
    with pytest.raises(InvalidAmountError, match="negative"):
        Money(-0.01, "UAH")


def test_money_add_and_currency_mismatch() -> None:
    assert (Money(0.1) + Money(0.2)).amount == pytest.approx(0.3)
    with pytest.raises(ValueError, match="Currency"):
        _ = Money(10, "UAH") + Money(10, "USD")


def test_money_subtract_currency_mismatch() -> None:
    with pytest.raises(ValueError, match="Currency"):
        _ = Money(10, "UAH") - Money(5, "USD")


@pytest.mark.parametrize("bad_number", [0, -1, -100])
def test_account_invalid_number(bad_number: int) -> None:
    with pytest.raises(InvalidAmountError, match="positive"):
        Account(number=bad_number, client="Alice", balance=Money(100))


def test_account_empty_client_raises_validation_error() -> None:
    with pytest.raises(DataValidationError) as exc_info:
        Account(number=1, client="   ", balance=Money(100))
    assert exc_info.value.field == "client"


def test_account_deposit_and_withdraw_boundary(account_factory) -> None:
    acc = account_factory(balance=100.0)
    acc.deposit(Money(50.25))
    assert acc.balance.amount == pytest.approx(150.25)

    acc.withdraw(Money(150.25))
    assert acc.balance.amount == pytest.approx(0.0)


@pytest.mark.parametrize("bad_amount", [0.0, -10.0])
def test_account_invalid_deposit_and_withdraw(account_factory, bad_amount: float) -> None:
    acc = account_factory(balance=100.0)
    with pytest.raises(InvalidAmountError):
        acc.deposit(Money(0.0)) if bad_amount == 0.0 else acc.deposit(Money(bad_amount))
    with pytest.raises(InvalidAmountError):
        acc.withdraw(Money(0.0)) if bad_amount == 0.0 else acc.withdraw(Money(bad_amount))


def test_account_withdraw_insufficient_funds(account_factory) -> None:
    acc = account_factory(balance=50.0)
    with pytest.raises(InsufficientFundsError, match="Insufficient"):
        acc.withdraw(Money(50.01))