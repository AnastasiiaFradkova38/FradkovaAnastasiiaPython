"""Repository layer for bank persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from bank_account_service.models import Account, Client, Transaction


class ClientRepository:
    """CRUD operations for Client entities."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str) -> Client:
        """Create and persist a new client."""
        client = Client(name=name)
        self.session.add(client)
        self.session.commit()
        self.session.refresh(client)
        return client

    def get_by_id(self, client_id: int) -> Client | None:
        """Return a client by ID or None."""
        return self.session.get(Client, client_id)


class AccountRepository:
    """CRUD operations for Account entities."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, account: Account) -> Account:
        """Persist a new account."""
        self.session.add(account)
        self.session.commit()
        self.session.refresh(account)
        return account

    def get_by_id(self, account_id: int) -> Account | None:
        """Return an account by ID or None."""
        return self.session.get(Account, account_id)

    def delete(self, account_id: int) -> bool:
        """Delete an account by ID."""
        account = self.get_by_id(account_id)
        if account is None:
            return False
        self.session.delete(account)
        self.session.commit()
        return True


class TransactionRepository:
    """Read operations for Transaction history."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_account(self, account_id: int) -> list[Transaction]:
        """Return all transactions for an account ordered by ID."""
        stmt = (
            select(Transaction)
            .where(Transaction.account_id == account_id)
            .order_by(Transaction.id.asc())
        )
        return list(self.session.scalars(stmt))