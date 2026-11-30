from pathlib import Path
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from bank_manager.db_api import find_account_by_number_dbapi
from bank_manager.models import Account
from bank_manager.repositories import AccountRepository, ClientRepository, TransactionRepository
from bank_manager.services import BankService


def test_account_crud(session: Session) -> None:
    client = ClientRepository(session).add("Alice")
    repo = AccountRepository(session)

    # Create
    acc = repo.add(Account(account_number="UA-001", balance=100.0, client_id=client.id))
    assert acc.id is not None

    # Read
    loaded = repo.get_by_number("UA-001")
    assert loaded is not None and loaded.balance == 100.0

    # Update
    updated = repo.update_balance(acc.id, 250.0)
    assert updated is not None and updated.balance == 250.0

    # Delete
    assert repo.delete(acc.id) is True
    assert repo.get_by_id(acc.id) is None


def test_deposit_withdraw_and_no_negative_balance(session: Session) -> None:
    client = ClientRepository(session).add("Bob")
    AccountRepository(session).add(
        Account(account_number="UA-002", balance=200.0, client_id=client.id)
    )
    service = BankService(session)

    service.deposit("UA-002", 50.0)
    assert service.check_balance("UA-002") == 250.0

    service.withdraw("UA-002", 100.0)
    assert service.check_balance("UA-002") == 150.0

    with pytest.raises(ValueError, match="Insufficient funds"):
        service.withdraw("UA-002", 500.0)
    assert service.check_balance("UA-002") == 150.0


def test_total_funds_aggregation(session: Session) -> None:
    client = ClientRepository(session).add("Charlie")
    repo = AccountRepository(session)
    repo.add(Account(account_number="UA-003", balance=300.0, client_id=client.id))
    repo.add(Account(account_number="UA-004", balance=700.5, client_id=client.id))

    assert BankService(session).get_total_funds() == pytest.approx(1000.5)


def test_transfer_money_success_and_history(session: Session) -> None:
    client = ClientRepository(session).add("Diana")
    repo = AccountRepository(session)
    a1 = repo.add(Account(account_number="UA-010", balance=1000.0, client_id=client.id))
    a2 = repo.add(Account(account_number="UA-020", balance=200.0, client_id=client.id))

    service = BankService(session)
    service.transfer_money("UA-010", "UA-020", 400.0)

    assert service.check_balance("UA-010") == 600.0
    assert service.check_balance("UA-020") == 600.0
    assert len(TransactionRepository(session).get_by_account(a1.id)) == 1
    assert len(TransactionRepository(session).get_by_account(a2.id)) == 1


def test_transfer_money_rollback_on_failure(session: Session) -> None:
    client = ClientRepository(session).add("Eve")
    repo = AccountRepository(session)
    a1 = repo.add(Account(account_number="UA-030", balance=500.0, client_id=client.id))

    service = BankService(session)
    with pytest.raises(ValueError, match="not found"):
        service.transfer_money("UA-030", "UA-MISSING", 200.0)

    session.refresh(a1)
    assert a1.balance == 500.0
    assert TransactionRepository(session).get_by_account(a1.id) == []


def test_unique_account_number_constraint(session: Session) -> None:
    client = ClientRepository(session).add("Taras")
    repo = AccountRepository(session)
    repo.add(Account(account_number="UA-DUP", balance=100.0, client_id=client.id))

    with pytest.raises(IntegrityError):
        repo.add(Account(account_number="UA-DUP", balance=200.0, client_id=client.id))
    session.rollback()


def test_dbapi_parameterized_search(tmp_path: Path) -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from bank_manager.models import Base

    db_file = tmp_path / "test_dbapi.db"
    eng = create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng)() as s:
        c = ClientRepository(s).add("Olena")
        AccountRepository(s).add(Account(account_number="UA-777", balance=999.0, client_id=c.id))

    row = find_account_by_number_dbapi(str(db_file), "UA-777")
    assert row == ("UA-777", "Olena", 999.0)