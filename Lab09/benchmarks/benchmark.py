from __future__ import annotations
import os
from pathlib import Path
import shutil
from statistics import mean
from time import perf_counter
import numpy as np
from bank_manager.analytics import (
    BankStatisticsCache,
    compute_risks_sequential,
    generate_balances,
    statistics_numpy,
    statistics_python,
)
from bank_manager.parallel import (
    compute_risks_processes,
    compute_risks_threads,
    read_logs_sequential,
    read_logs_threads,
    simulate_concurrent_balance_updates,
)


def measure_mean(fn, *args, repeats: int = 5) -> float:
    times: list[float] = []
    for _ in range(repeats):
        start = perf_counter()
        fn(*args)
        times.append(perf_counter() - start)
    return mean(times)


def benchmark_statistics() -> None:
    print("\n=== 1. PYTHON BASELINE VS NUMPY (5 repeats) ===")
    print(f"{'Dataset':>10} | {'Python (s)':>11} | {'NumPy (s)':>11} | {'Speedup':>9}")
    print("-" * 50)
    for size in (10_000, 100_000, 500_000):
        data = generate_balances(size)
        arr = np.asarray(data, dtype=np.float64)
        py_t = measure_mean(statistics_python, data, repeats=5)
        np_t = measure_mean(statistics_numpy, arr, repeats=5)
        print(f"{size:>10} | {py_t:>11.5f} | {np_t:>11.5f} | {py_t / np_t:>8.2f}x")


def benchmark_workers() -> None:
    print(f"\n=== 2. CPU-BOUND SCALING (CPU count: {os.cpu_count()}) ===")
    data = generate_balances(50_000)
    seq_t = measure_mean(compute_risks_sequential, data, repeats=3)
    print(f"Sequential baseline (50,000 accounts): {seq_t:.4f} s\n")
    print(f"{'Workers':>8} | {'Threads (s)':>12} | {'Thr Speedup':>11} | {'Processes (s)':>13} | {'Proc Speedup':>12}")
    print("-" * 68)
    for w in (1, 2, 4, 8):
        th_t = measure_mean(compute_risks_threads, data, w, repeats=3)
        pr_t = measure_mean(compute_risks_processes, data, w, repeats=3)
        print(
            f"{w:>8} | {th_t:>12.4f} | {seq_t / th_t:>10.2f}x | "
            f"{pr_t:>13.4f} | {seq_t / pr_t:>11.2f}x"
        )


def benchmark_io_threads() -> None:
    print("\n=== 3. I/O-BOUND: READING OPERATION LOGS (16 files x 20,000 lines) ===")
    tmp_dir = Path("tmp_logs")
    tmp_dir.mkdir(exist_ok=True)
    paths: list[Path] = []
    content = "\n".join("125.50" for _ in range(20_000))
    for i in range(16):
        p = tmp_dir / f"ops_{i}.log"
        p.write_text(content, encoding="utf-8")
        paths.append(p)

    try:
        seq_t = measure_mean(read_logs_sequential, paths, repeats=5)
        thr_t = measure_mean(read_logs_threads, paths, 4, repeats=5)
        print(f"Sequential I/O: {seq_t:.4f} s | ThreadPoolExecutor(4): {thr_t:.4f} s | Speedup: {seq_t / thr_t:.2f}x")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def benchmark_caching() -> None:
    print("\n=== 4. CACHING (Cold vs Warm + Invalidation) ===")
    cache_svc = BankStatisticsCache(generate_balances(200_000))
    t0 = perf_counter()
    res1 = cache_svc.get_summary()
    cold_t = perf_counter() - t0

    t0 = perf_counter()
    res2 = cache_svc.get_summary()
    warm_t = perf_counter() - t0

    cache_svc.deposit_to_first(10_000.0)  # Invalidate
    res3 = cache_svc.get_summary()
    print(f"Cold cache: {cold_t:.6f} s | Warm cache: {warm_t:.6f} s | Speedup: {cold_t / max(warm_t, 1e-9):.1f}x")
    print(f"Cache info: {cache_svc._cached_summary.cache_info()}")
    print(f"Total before deposit: {res1['total']:.2f} | After invalidation: {res3['total']:.2f}")
    assert res1["total"] == res2["total"]
    assert res3["total"] > res1["total"]


def benchmark_synchronization() -> None:
    print("\n=== 5. SYNCHRONIZATION (Race Condition vs Lock) ===")
    unsafe_val, expected = simulate_concurrent_balance_updates(use_lock=False)
    safe_val, _ = simulate_concurrent_balance_updates(use_lock=True)
    print(f"Expected balance: {expected:.2f}")
    print(f"Without Lock:     {unsafe_val:.2f} (lost updates: {expected - unsafe_val:.0f})")
    print(f"With Lock:        {safe_val:.2f} (exact match: {safe_val == expected})")


if __name__ == "__main__":
    benchmark_statistics()
    benchmark_workers()
    benchmark_io_threads()
    benchmark_caching()
    benchmark_synchronization()