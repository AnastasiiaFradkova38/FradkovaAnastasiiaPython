"""Integration tests for repositories, transactions, constraints, and DB-API."""

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from bank_account_service.db_api import find_account_by_number_dbapi
from bank_account_service.models import Account, Base
from bank_account_service.repositories import (
    AccountRepository,
    ClientRepository,
    TransactionRepository,
)
from bank_account_service.services import BankService


def test_account_crud(session: Session) -> None:
    """Verify Create, Read, and Delete operations on accounts."""
    client = ClientRepository(session).add("Alice")
    repo = AccountRepository(session)

    acc = repo.add(Account(account_number="UA-001", balance=100.0, client_id=client.id))
    assert acc.id is not None

    loaded = repo.get_by_number("UA-001")
    assert loaded is not None and loaded.balance == 100.0

    assert repo.delete(acc.id) is True
    assert repo.get_by_id(acc.id) is None


def test_deposit_withdraw_and_no_negative_balance(session: Session) -> None:
    """Verify deposits, withdrawals, and rejection of negative balances."""
    client = ClientRepository(session).add("Bob")
    AccountRepository(session).add(
        Account(account_number="UA-002", balance=200.0, client_id=client.id)
    )
    service = BankService(session)

    assert service.deposit("UA-002", 50.0).balance == 250.0
    assert service.withdraw("UA-002", 100.0).balance == 150.0

    with pytest.raises(ValueError, match="Insufficient funds"):
        service.withdraw("UA-002", 500.0)


def test_transfer_rollback_on_failure(session: Session) -> None:
    """Verify failed transfer rolls back balance and transaction history."""
    client = ClientRepository(session).add("Eve")
    repo = AccountRepository(session)
    a1 = repo.add(Account(account_number="UA-030", balance=500.0, client_id=client.id))

    with pytest.raises(ValueError, match="not found"):
        BankService(session).transfer_money("UA-030", "UA-MISSING", 200.0)

    session.refresh(a1)
    assert a1.balance == 500.0
    assert TransactionRepository(session).get_by_account(a1.id) == []


def test_unique_account_number_constraint(session: Session) -> None:
    """Verify duplicate account numbers raise IntegrityError."""
    client = ClientRepository(session).add("Taras")
    repo = AccountRepository(session)
    repo.add(Account(account_number="UA-DUP", balance=100.0, client_id=client.id))

    with pytest.raises(IntegrityError):
        repo.add(Account(account_number="UA-DUP", balance=200.0, client_id=client.id))
    session.rollback()


def test_dbapi_parameterized_search(tmp_path: Path) -> None:
    """Verify direct sqlite3 DB-API parameterized search."""
    db_file = tmp_path / "test_dbapi.db"
    eng = create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng)() as s:
        c = ClientRepository(s).add("Olena")
        AccountRepository(s).add(
            Account(account_number="UA-777", balance=999.0, client_id=c.id)
        )

    assert find_account_by_number_dbapi(str(db_file), "UA-777") == (
        "UA-777",
        "Olena",
        999.0,
    )
