"""Concurrency, multiprocessing, and Lock synchronization utilities."""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from threading import Lock, Thread

from bank_account_service.analytics import compute_account_risk


def compute_risks_threads(balances: list[float], workers: int = 4) -> list[float]:
    """Compute risk scores using ThreadPoolExecutor."""
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(compute_account_risk, balances))


def compute_risks_processes(
    balances: list[float],
    workers: int = 4,
    chunksize: int = 250,
) -> list[float]:
    """Compute risk scores using ProcessPoolExecutor."""
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(compute_account_risk, balances, chunksize=chunksize))


def simulate_concurrent_balance_updates(
    *,
    num_threads: int = 8,
    ops_per_thread: int = 200,
    use_lock: bool = True,
) -> tuple[float, float]:
    """Simulate concurrent updates in shared memory to demonstrate Lock synchronization."""
    state = {"balance": 1000.0}
    lock = Lock()
    expected = 1000.0 + num_threads * ops_per_thread * 1.0

    def worker() -> None:
        for _ in range(ops_per_thread):
            if use_lock:
                with lock:
                    current = state["balance"]
                    time.sleep(0)
                    state["balance"] = current + 1.0
            else:
                current = state["balance"]
                time.sleep(0)
                state["balance"] = current + 1.0

    threads = [Thread(target=worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    return state["balance"], expected
