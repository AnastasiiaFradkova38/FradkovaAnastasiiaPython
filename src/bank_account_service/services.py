"""Business logic and transactional operations for bank accounts."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bank_account_service.models import Account, Transaction


class BankService:
    """Service layer handling deposits, withdrawals, and atomic transfers."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def deposit(self, account_number: str, amount: float) -> Account:
        """Deposit a positive amount to an account."""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        account = self._get_account_or_raise(account_number)
        account.balance = round(account.balance + amount, 2)
        self.session.add(
            Transaction(account_id=account.id, operation="deposit", amount=amount)
        )
        self.session.commit()
        self.session.refresh(account)
        return account

    def withdraw(self, account_number: str, amount: float) -> Account:
        """Withdraw a positive amount without allowing negative balance."""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        account = self._get_account_or_raise(account_number)
        if account.balance < amount:
            raise ValueError("Insufficient funds: negative balance is forbidden")
        account.balance = round(account.balance - amount, 2)
        self.session.add(
            Transaction(account_id=account.id, operation="withdraw", amount=amount)
        )
        self.session.commit()
        self.session.refresh(account)
        return account

    def get_total_funds(self) -> float:
        """Return sum of all account balances."""
        total = self.session.scalar(select(func.sum(Account.balance)))
        return float(total) if total is not None else 0.0

    def transfer_money(
        self, from_account_number: str, to_account_number: str, amount: float
    ) -> None:
        """Atomically transfer funds between two accounts."""
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")
        if from_account_number == to_account_number:
            raise ValueError("Cannot transfer to the same account")
        try:
            sender = self._get_account_or_raise(from_account_number)
            receiver = self._get_account_or_raise(to_account_number)
            if sender.balance < amount:
                raise ValueError("Insufficient funds for transfer")

            sender.balance = round(sender.balance - amount, 2)
            receiver.balance = round(receiver.balance + amount, 2)
            self.session.add(
                Transaction(
                    account_id=sender.id, operation="transfer_out", amount=amount
                )
            )
            self.session.add(
                Transaction(
                    account_id=receiver.id, operation="transfer_in", amount=amount
                )
            )
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def _get_account_or_raise(self, account_number: str) -> Account:
        stmt = select(Account).where(Account.account_number == account_number)
        account = self.session.scalar(stmt)
        if account is None:
            raise ValueError(f"Account {account_number} not found")
        return account
