from dataclasses import dataclass
from domain_app.exceptions import InvalidAmountError


@dataclass(frozen=True, slots=True)
class Money:
    amount: float
    currency: str = "UAH"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise InvalidAmountError("Money amount cannot be negative")

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")
        return Money(round(self.amount + other.amount, 2), self.currency)

    def __sub__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")
        if self.amount < other.amount:
            raise InvalidAmountError("Resulting money amount cannot be negative")
        return Money(round(self.amount - other.amount, 2), self.currency)

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.currency}"