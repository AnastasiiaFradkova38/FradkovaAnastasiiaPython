from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from domain_app.exceptions import InsufficientFundsError, InvalidAmountError
from domain_app.value_objects import Money


@dataclass
class Customer:
    id: int
    name: str
    email: str


@dataclass(frozen=True, slots=True)
class Transaction:
    operation: str
    amount: Money
    timestamp: datetime = field(default_factory=datetime.now)

    def __str__(self) -> str:
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {self.operation.upper()}: {self.amount}"


class Account(ABC):
    def __init__(self, number: int, owner: Customer, initial_balance: Money) -> None:
        self._number = number
        self._owner = owner
        self._balance = initial_balance
        self._transactions: list[Transaction] = []

    @property
    def id(self) -> int:
        return self._number

    @property
    def number(self) -> int:
        return self._number

    @property
    def owner(self) -> Customer:
        return self._owner

    @property
    def balance(self) -> Money:
        return self._balance

    def deposit(self, amount: Money) -> None:
        if amount.amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive")
        self._balance = self._balance + amount
        self._transactions.append(Transaction("deposit", amount))

    @abstractmethod
    def withdraw(self, amount: Money) -> None:
        """Withdraw funds according to account rules."""

    def to_dict(self) -> dict[str, object]:
        return {
            "number": self._number,
            "owner": self._owner.name,
            "balance": self._balance.amount,
            "currency": self._balance.currency,
            "type": self.__class__.__name__,
        }

    def __len__(self) -> int:
        return len(self._transactions)

    def __iter__(self) -> Iterator[Transaction]:
        return iter(self._transactions)

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(number={self._number}, "
            f"owner={self._owner.name!r}, balance={self._balance})"
        )

    def __str__(self) -> str:
        return f"{self.__class__.__name__} #{self._number} ({self._owner.name}): {self._balance}"


class CurrentAccount(Account):
    def __init__(
        self,
        number: int,
        owner: Customer,
        initial_balance: Money,
        withdrawal_fee_percent: float = 0.0,
    ) -> None:
        super().__init__(number, owner, initial_balance)
        self._withdrawal_fee_percent = withdrawal_fee_percent

    def withdraw(self, amount: Money) -> None:
        if amount.amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive")
        fee = Money(round(amount.amount * self._withdrawal_fee_percent / 100, 2), amount.currency)
        total_debit = amount + fee
        if self._balance.amount < total_debit.amount:
            raise InsufficientFundsError(
                f"Insufficient funds on account #{self._number}: "
                f"available {self._balance}, required {total_debit}"
            )
        self._balance = self._balance - total_debit
        self._transactions.append(Transaction("withdraw", total_debit))


class SavingsAccount(Account):
    def __init__(
        self,
        number: int,
        owner: Customer,
        initial_balance: Money,
        interest_rate: float = 5.0,
    ) -> None:
        super().__init__(number, owner, initial_balance)
        if not (0 <= interest_rate <= 100):
            raise ValueError("Interest rate must be between 0 and 100")
        self._interest_rate = interest_rate

    @property
    def interest_rate(self) -> float:
        return self._interest_rate

    def withdraw(self, amount: Money) -> None:
        if amount.amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive")
        if self._balance.amount < amount.amount:
            raise InsufficientFundsError(
                f"Cannot withdraw {amount} from savings account #{self._number} "
                f"(balance: {self._balance})"
            )
        self._balance = self._balance - amount
        self._transactions.append(Transaction("withdraw", amount))

    def apply_interest(self) -> Money:
        interest = Money(
            round(self._balance.amount * self._interest_rate / 100, 2),
            self._balance.currency,
        )
        if interest.amount > 0:
            self.deposit(interest)
        return interest