from typing import Protocol
from bank_app.exceptions import AccountNotFoundError
from bank_app.models import Account, Money


class Notifier(Protocol):
    def send(self, recipient: str, message: str) -> None: ...


class AccountRepository(Protocol):
    def add(self, account: Account) -> None: ...
    def get(self, number: int) -> Account | None: ...
    def all(self) -> list[Account]: ...


class InMemoryAccountRepository:
    def __init__(self) -> None:
        self._items: dict[int, Account] = {}

    def add(self, account: Account) -> None:
        self._items[account.number] = account

    def get(self, number: int) -> Account | None:
        return self._items.get(number)

    def all(self) -> list[Account]:
        return list(self._items.values())


class BankService:
    def __init__(self, repository: AccountRepository, notifier: Notifier) -> None:
        self._repository = repository
        self._notifier = notifier

    def register(self, account: Account) -> None:
        self._repository.add(account)

    def find_account(self, number: int) -> Account:
        account = self._repository.get(number)
        if account is None:
            raise AccountNotFoundError(f"Account #{number} not found")
        return account

    def deposit(self, number: int, amount: Money) -> Money:
        account = self.find_account(number)
        account.deposit(amount)
        self._notifier.send(account.client, f"Deposited {amount.amount:.2f} {amount.currency}")
        return account.balance

    def withdraw(self, number: int, amount: Money) -> Money:
        account = self.find_account(number)
        account.withdraw(amount)
        self._notifier.send(account.client, f"Withdrew {amount.amount:.2f} {amount.currency}")
        return account.balance

    def check_balance(self, number: int) -> Money:
        return self.find_account(number).balance

    def calculate_total_funds(self, currency: str = "UAH") -> Money:
        total = Money(0.0, currency)
        for acc in self._repository.all():
            if acc.balance.currency == currency:
                total = total + acc.balance
        return total


class AsyncRateClient(Protocol):
    async def fetch_rate(self, currency: str) -> float: ...


class AsyncCurrencyConverter:
    def __init__(self, client: AsyncRateClient) -> None:
        self._client = client

    async def convert_to_uah(self, money: Money) -> Money:
        if money.currency == "UAH":
            return money
        rate = await self._client.fetch_rate(money.currency)
        return Money(round(money.amount * rate, 2), "UAH")