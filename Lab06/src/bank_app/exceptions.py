class BankError(Exception):
    """Base banking exception."""


class InsufficientFundsError(BankError):
    """Raised when withdrawal exceeds balance."""


class InvalidAmountError(BankError):
    """Raised when amount or balance is invalid."""


class AccountNotFoundError(BankError):
    """Raised when account is not found."""


class DataValidationError(BankError):
    """Raised when imported record is invalid."""

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class ConfigurationError(BankError):
    """Raised when configuration is invalid."""