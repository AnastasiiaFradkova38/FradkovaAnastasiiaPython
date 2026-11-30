from sqlalchemy import select
from sqlalchemy.orm import Session
from bank_manager.models import Account, Client, Transaction


class ClientRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str) -> Client:
        client = Client(name=name)
        self.session.add(client)
        self.session.commit()
        self.session.refresh(client)
        return client

    def get_by_id(self, client_id: int) -> Client | None:
        return self.session.get(Client, client_id)

    def get_all(self) -> list[Client]:
        return list(self.session.scalars(select(Client)))

    def delete(self, client_id: int) -> bool:
        client = self.get_by_id(client_id)
        if client is None:
            return False
        self.session.delete(client)
        self.session.commit()
        return True


class AccountRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, account: Account) -> Account:
        self.session.add(account)
        self.session.commit()
        self.session.refresh(account)
        return account

    def get_by_id(self, account_id: int) -> Account | None:
        return self.session.get(Account, account_id)

    def get_by_number(self, account_number: str) -> Account | None:
        stmt = select(Account).where(Account.account_number == account_number)
        return self.session.scalar(stmt)

    def get_all(self) -> list[Account]:
        return list(self.session.scalars(select(Account)))

    def update_balance(self, account_id: int, new_balance: float) -> Account | None:
        account = self.get_by_id(account_id)
        if account is None:
            return None
        if new_balance < 0:
            raise ValueError("Balance cannot be negative")
        account.balance = new_balance
        self.session.commit()
        self.session.refresh(account)
        return account

    def delete(self, account_id: int) -> bool:
        account = self.get_by_id(account_id)
        if account is None:
            return False
        self.session.delete(account)
        self.session.commit()
        return True


class TransactionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, account_id: int, operation: str, amount: float) -> Transaction:
        tx = Transaction(account_id=account_id, operation=operation, amount=amount)
        self.session.add(tx)
        self.session.commit()
        self.session.refresh(tx)
        return tx

    def get_by_account(self, account_id: int) -> list[Transaction]:
        stmt = (
            select(Transaction)
            .where(Transaction.account_id == account_id)
            .order_by(Transaction.id.asc())
        )
        return list(self.session.scalars(stmt))