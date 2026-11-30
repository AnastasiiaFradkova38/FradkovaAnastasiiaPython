class BankError(Exception):
    """Base exception for banking domain."""


class InsufficientFundsError(BankError):
    """Raised when withdrawal exceeds available funds."""


class InvalidAmountError(BankError):
    """Raised when a negative or zero amount is provided."""


class AccountNotFoundError(BankError):
    """Raised when an account is not found in the repository."""