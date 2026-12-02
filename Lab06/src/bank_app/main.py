"""Entry point for the bank application."""

from bank_app.models import Account, Money


def main() -> None:
    """Run basic bank account operations."""
    account = Account(
        number=1,
        client="Alice",
        balance=Money(1000.0),
    )
    account.deposit(Money(200.0))
    account.withdraw(Money(150.0))
    print(
        f"Balance: {account.balance.amount:.2f} "
        f"{account.balance.currency}"
    )


if __name__ == "__main__":
    main()