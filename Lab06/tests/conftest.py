from unittest.mock import Mock
import pytest
from bank_app.models import Account, Money
from bank_app.services import BankService, InMemoryAccountRepository, Notifier
from collections.abc import Iterator

@pytest.fixture
def account_factory():
    def _create(
        *,
        number: int = 1,
        client: str = "Alice",
        balance: float = 1000.0,
        currency: str = "UAH",
    ) -> Account:
        return Account(number=number, client=client, balance=Money(balance, currency))

    return _create


@pytest.fixture
def repository(account_factory) -> Iterator[InMemoryAccountRepository]:
    repo = InMemoryAccountRepository()
    repo.add(account_factory(number=1, client="Alice", balance=1000.0))
    repo.add(account_factory(number=2, client="Bob", balance=500.5))
    yield repo
    repo._items.clear()


@pytest.fixture
def mock_notifier() -> Mock:
    return Mock(spec=Notifier)


@pytest.fixture
def bank_service(repository: InMemoryAccountRepository, mock_notifier: Mock) -> BankService:
    return BankService(repository=repository, notifier=mock_notifier)