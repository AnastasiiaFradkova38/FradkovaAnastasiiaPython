from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Lock, Thread
import time
from bank_manager.analytics import compute_account_risk


def compute_risks_threads(balances: list[float], workers: int = 4) -> list[float]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(compute_account_risk, balances))


def compute_risks_processes(
    balances: list[float],
    workers: int = 4,
    chunksize: int = 250,
) -> list[float]:
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(compute_account_risk, balances, chunksize=chunksize))


def _read_and_sum_log(path: Path) -> float:
    total = 0.0
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            total += float(line.strip())
    return total


def read_logs_sequential(paths: list[Path]) -> float:
    return sum(_read_and_sum_log(p) for p in paths)


def read_logs_threads(paths: list[Path], workers: int = 4) -> float:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return sum(executor.map(_read_and_sum_log, paths))


def simulate_concurrent_balance_updates(
    *,
    num_threads: int = 8,
    ops_per_thread: int = 200,
    use_lock: bool = True,
) -> tuple[float, float]:
    """Simulates concurrent +10 / -10 updates in shared memory to show Lock synchronization."""
    state = {"balance": 1000.0}
    lock = Lock()
    expected = 1000.0 + num_threads * ops_per_thread * 1.0

    def worker() -> None:
        for _ in range(ops_per_thread):
            if use_lock:
                with lock:
                    current = state["balance"]
                    time.sleep(0)  # Yield to another thread
                    state["balance"] = current + 1.0
            else:
                current = state["balance"]
                time.sleep(0)  # Forces context switch -> race condition
                state["balance"] = current + 1.0

    threads = [Thread(target=worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    return state["balance"], expected