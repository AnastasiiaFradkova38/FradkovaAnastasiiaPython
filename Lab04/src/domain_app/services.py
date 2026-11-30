from domain_app.exceptions import AccountNotFoundError
from domain_app.models import Account
from domain_app.protocols import Notifier
from domain_app.repositories import InMemoryRepository
from domain_app.value_objects import Money


class ConsoleNotifier:
    def send(self, recipient: str, message: str) -> None:
        print(f"[Notification -> {recipient}]: {message}")


class BankService:
    def __init__(
        self,
        repository: InMemoryRepository[Account],
        notifier: Notifier,
    ) -> None:
        self._repository = repository
        self._notifier = notifier

    def register_account(self, account: Account) -> None:
        self._repository.add(account)
        self._notifier.send(
            account.owner.email,
            f"Opened {account.__class__.__name__} #{account.number} with balance {account.balance}",
        )

    def find_account(self, number: int) -> Account:
        account = self._repository.get(number)
        if account is None:
            raise AccountNotFoundError(f"Account #{number} not found")
        return account

    def deposit(self, number: int, amount: Money) -> Money:
        account = self.find_account(number)
        account.deposit(amount)
        self._notifier.send(
            account.owner.email,
            f"Deposited {amount} to account #{number}. New balance: {account.balance}",
        )
        return account.balance

    def withdraw(self, number: int, amount: Money) -> Money:
        account = self.find_account(number)
        account.withdraw(amount)
        self._notifier.send(
            account.owner.email,
            f"Withdrew {amount} from account #{number}. New balance: {account.balance}",
        )
        return account.balance

    def check_balance(self, number: int) -> Money:
        return self.find_account(number).balance

    def calculate_total_funds(self, currency: str = "UAH") -> Money:
        total = Money(0.0, currency)
        for acc in self._repository.all():
            if acc.balance.currency == currency:
                total = total + acc.balance
        return total