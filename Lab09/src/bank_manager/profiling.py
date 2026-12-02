from __future__ import annotations
import cProfile
import pstats
import tracemalloc
import numpy as np
from bank_manager.analytics import generate_balances, statistics_numpy, statistics_python


def run_cprofile() -> None:
    print("=== cProfile: statistics_python (500,000 operations) ===")
    balances = generate_balances(500_000)
    profiler = cProfile.Profile()
    profiler.enable()
    statistics_python(balances)
    profiler.disable()

    stats = pstats.Stats(profiler)
    stats.sort_stats("cumulative")
    stats.print_stats(10)


def run_tracemalloc() -> None:
    print("=== tracemalloc: Python list vs NumPy array (500,000 floats) ===")
    tracemalloc.start()
    py_list = generate_balances(500_000)
    _, py_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    np_arr = np.asarray(py_list, dtype=np.float64)
    _ = statistics_numpy(np_arr)
    _, np_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Python list generation peak memory: {py_peak / (1024 * 1024):.2f} MB")
    print(f"NumPy array + stats peak memory:    {np_peak / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    run_cprofile()
    run_tracemalloc()