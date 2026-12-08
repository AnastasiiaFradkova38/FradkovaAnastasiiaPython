"""Unified entry point demonstrating all functional capabilities of Bank Account Service."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from time import perf_counter

import uvicorn

from bank_account_service.analytics import (
    BankStatisticsCache,
    generate_balances,
    statistics_numpy,
    statistics_python,
)
from bank_account_service.api import app
from bank_account_service.config import configure_logging, get_settings
from bank_account_service.database import SessionLocal, engine
from bank_account_service.db_api import find_account_by_number_dbapi
from bank_account_service.models import Account, Base
from bank_account_service.parallel import simulate_concurrent_balance_updates
from bank_account_service.profiling import run_cprofile, run_tracemalloc
from bank_account_service.repositories import (
    AccountRepository,
    ClientRepository,
    TransactionRepository,
)
from bank_account_service.services import BankService

logger = logging.getLogger(__name__)


def demo_persistence_and_transactions() -> None:
    """Demonstrate SQLite ORM, CRUD, atomic transfers, rollback, and DB-API."""
    print("\n" + "=" * 60)
    print("1. PERSISTENCE, CRUD, TRANSACTIONS & DB-API (Labs 1, 7)")
    print("=" * 60)

    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        client_repo = ClientRepository(session)
        account_repo = AccountRepository(session)
        tx_repo = TransactionRepository(session)
        service = BankService(session)

        if account_repo.get_by_number("UA-1001") is None:
            alice = client_repo.add("Alice Koval")
            bob = client_repo.add("Bob Melnyk")
            account_repo.add(
                Account(account_number="UA-1001", balance=2500.0, client_id=alice.id)
            )
            account_repo.add(
                Account(account_number="UA-1002", balance=1000.0, client_id=bob.id)
            )

        print(f"Initial total bank funds: {service.get_total_funds():.2f} UAH")
        service.deposit("UA-1001", 500.0)
        service.transfer_money("UA-1001", "UA-1002", 750.0)

        try:
            service.transfer_money("UA-1001", "UA-NONEXISTENT", 100.0)
        except ValueError as exc:
            print(f"Rollback verified on failed transfer: {exc}")

        print("\nCurrent accounts:")
        for acc in account_repo.get_all():
            print(
                f"  {acc.account_number} | {acc.client.name:15} | "
                f"Type: {acc.account_type:7} | Balance: {acc.balance:.2f} UAH"
            )

        acc1 = account_repo.get_by_number("UA-1001")
        if acc1 is not None:
            txs = tx_repo.get_by_account(acc1.id)
            print(
                f"\nRecent transactions for {acc1.account_number} (total: {len(txs)}):"
            )
            for tx in txs[-3:]:
                print(
                    f"  [{tx.created_at:%Y-%m-%d %H:%M}] "
                    f"{tx.operation:12} | {tx.amount:.2f}"
                )

        print(
            f"\nTotal bank funds after operations: {service.get_total_funds():.2f} UAH"
        )

    settings = get_settings()
    if settings.database_url.startswith("sqlite:///"):
        db_path = settings.database_url.replace("sqlite:///", "", 1)
        if Path(db_path).exists():
            row = find_account_by_number_dbapi(db_path, "UA-1002")
            print(f"DB-API parameterized search (UA-1002): {row}")


def demo_analytics_and_concurrency() -> None:
    """Demonstrate NumPy vectorization, caching with invalidation, and Lock."""
    print("\n" + "=" * 60)
    print("2. ANALYTICS, NUMPY, CACHING & SYNCHRONIZATION (Lab 9)")
    print("=" * 60)

    data = generate_balances(100_000)

    t0 = perf_counter()
    py_stats = statistics_python(data)
    py_time = perf_counter() - t0

    t0 = perf_counter()
    np_stats = statistics_numpy(data)
    np_time = perf_counter() - t0

    print(
        f"100,000 accounts stats | Python: {py_time:.5f}s | NumPy: {np_time:.5f}s | "
        f"Speedup: {py_time / max(np_time, 1e-9):.2f}x"
    )
    print(f"Average balance: {np_stats['average']:.2f} | Std: {np_stats['std']:.2f}")
    assert abs(py_stats["total"] - np_stats["total"]) < 1e-3

    cache_svc = BankStatisticsCache(data[:10_000])
    t0 = perf_counter()
    before = cache_svc.get_summary()["total"]
    cold = perf_counter() - t0

    t0 = perf_counter()
    _ = cache_svc.get_summary()
    warm = perf_counter() - t0

    cache_svc.deposit_to_first(500.0)
    after = cache_svc.get_summary()["total"]
    print(
        f"Cache cold: {cold:.6f}s | warm: {warm:.6f}s | "
        f"Invalidation check: {before:.2f} -> {after:.2f}"
    )

    safe_val, expected = simulate_concurrent_balance_updates(
        num_threads=4, ops_per_thread=100, use_lock=True
    )
    print(
        f"Thread-safe balance update with Lock: {safe_val:.2f} "
        f"(expected {expected:.2f})"
    )


def demo_profiling() -> None:
    """Run cProfile and tracemalloc bottleneck analysis."""
    print("\n" + "=" * 60)
    print("3. PROFILING: cProfile & tracemalloc (Lab 9)")
    print("=" * 60)
    run_cprofile()
    run_tracemalloc()


def main() -> None:
    """Parse CLI arguments and run either full showcase or REST API server."""
    settings = get_settings()
    configure_logging(settings.log_level)

    parser = argparse.ArgumentParser(
        description="Bank Account Service — Unified Project Entry Point"
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start the FastAPI REST API server (http://127.0.0.1:8000/docs)",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Include cProfile and tracemalloc output in the demo",
    )
    args = parser.parse_args()

    if args.serve:
        logger.info("Starting REST API server in %s mode...", settings.app_env)
        uvicorn.run(app, host="127.0.0.1", port=8000)
        return

    logger.info("Running full functional showcase (%s)...", settings.app_name)
    demo_persistence_and_transactions()
    demo_analytics_and_concurrency()
    if args.profile:
        demo_profiling()

    print("\n" + "=" * 60)
    print("Showcase complete! Run with --serve to start FastAPI REST API.")
    print("=" * 60)


if __name__ == "__main__":
    main()
