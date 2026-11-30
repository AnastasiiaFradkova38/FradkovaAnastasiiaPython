from bank_manager.database import SessionLocal, engine
from bank_manager.db_api import find_account_by_number_dbapi
from bank_manager.models import Account, Base
from bank_manager.repositories import AccountRepository, ClientRepository, TransactionRepository
from bank_manager.services import BankService


def main() -> None:
    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        client_repo = ClientRepository(session)
        account_repo = AccountRepository(session)
        tx_repo = TransactionRepository(session)
        service = BankService(session)

        if account_repo.get_by_number("UA-1001") is None:
            alice = client_repo.add("Alice Koval")
            bob = client_repo.add("Bob Melnyk")
            account_repo.add(Account(account_number="UA-1001", balance=2500.0, client_id=alice.id))
            account_repo.add(Account(account_number="UA-1002", balance=1000.0, client_id=bob.id))

        print("Initial total funds:", f"{service.get_total_funds():.2f}")
        service.deposit("UA-1001", 500.0)
        service.transfer_money("UA-1001", "UA-1002", 750.0)

        print("\nAccounts after operations:")
        for acc in account_repo.get_all():
            print(f"  {acc.account_number} | {acc.client.name:15} | Balance: {acc.balance:.2f}")

        acc1 = account_repo.get_by_number("UA-1001")
        if acc1:
            print(f"\nTransaction history for {acc1.account_number}:")
            for tx in tx_repo.get_by_account(acc1.id):
                print(f"  [{tx.created_at:%Y-%m-%d %H:%M}] {tx.operation:12} | {tx.amount:.2f}")

        print(f"\nTotal bank funds: {service.get_total_funds():.2f}")

    # Демонстрація DB-API з параметризованим запитом
    raw_row = find_account_by_number_dbapi("bank.db", "UA-1002")
    print("DB-API parameterized search (UA-1002):", raw_row)


if __name__ == "__main__":
    main()