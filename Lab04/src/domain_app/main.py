from domain_app.dto import AccountPayload, account_from_payload
from domain_app.exceptions import InsufficientFundsError
from domain_app.models import Account, CurrentAccount, Customer, SavingsAccount
from domain_app.protocols import Serializable
from domain_app.repositories import InMemoryRepository
from domain_app.services import BankService, ConsoleNotifier
from domain_app.value_objects import Money


def main() -> None:
    repository = InMemoryRepository[Account]()
    notifier = ConsoleNotifier()
    bank = BankService(repository=repository, notifier=notifier)

    alice = Customer(id=1, name="Alice", email="alice@example.com")
    bob = Customer(id=2, name="Bob", email="bob@example.com")

    acc1 = CurrentAccount(
        number=101,
        owner=alice,
        initial_balance=Money(5000.0, "UAH"),
        withdrawal_fee_percent=1.0,
    )
    acc2 = SavingsAccount(
        number=102,
        owner=bob,
        initial_balance=Money(12000.0, "UAH"),
        interest_rate=8.0,
    )

    payload: AccountPayload = {
        "number": 103,
        "owner_id": 3,
        "owner_name": "Charlie",
        "owner_email": "charlie@example.com",
        "balance": 3500.0,
        "currency": "UAH",
        "account_type": "savings",
    }
    acc3 = account_from_payload(payload)

    for acc in (acc1, acc2, acc3):
        bank.register_account(acc)

    print("\n--- Operations ---")
    bank.deposit(101, Money(1500.0, "UAH"))
    bank.withdraw(101, Money(2000.0, "UAH"))

    try:
        bank.withdraw(103, Money(9999.0, "UAH"))
    except InsufficientFundsError as exc:
        print(f"Blocked invalid withdrawal: {exc}")

    acc2.apply_interest()
    print(f"After interest: {acc2}")

    print("\n--- Account #101 Transactions ---")
    print(f"Total transactions: {len(acc1)}")
    for tx in acc1:
        print(f"  {tx}")

    print(f"\nAccount #102 in repository: {102 in repository}")
    print(f"Account implements Serializable: {isinstance(acc1, Serializable)}")
    print(f"Serialized Account #101: {acc1.to_dict()}")

    print(f"\nTotal bank funds: {bank.calculate_total_funds('UAH')}")

    # bad_id: int = "101"
    # bank.check_balance("101")
    # repository.add(alice)

if __name__ == "__main__":
    main()