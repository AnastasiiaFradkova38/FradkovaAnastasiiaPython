from dataclasses import asdict, dataclass
from bank_app.exceptions import InsufficientFundsError, InvalidAmountError, DataValidationError


@dataclass(frozen=True, slots=True)
class Money:
    amount: float
    currency: str = "UAH"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise InvalidAmountError("Amount cannot be negative")

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        return Money(round(self.amount + other.amount, 2), self.currency)

    def __sub__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        if self.amount < other.amount:
            raise InsufficientFundsError("Insufficient funds")
        return Money(round(self.amount - other.amount, 2), self.currency)


@dataclass
class Account:
    number: int
    client: str
    balance: Money

    def __post_init__(self) -> None:
        if self.number <= 0:
            raise InvalidAmountError("Account number must be positive")
        if not self.client.strip():
            raise DataValidationError("Client name cannot be empty", field="client")

    def deposit(self, amount: Money) -> None:
        if amount.amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive")
        self.balance = self.balance + amount

    def withdraw(self, amount: Money) -> None:
        if amount.amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive")
        self.balance = self.balance - amount

    def to_dict(self) -> dict[str, object]:
        return {
            "number": self.number,
            "client": self.client,
            "balance": self.balance.amount,
            "currency": self.balance.currency,
        }