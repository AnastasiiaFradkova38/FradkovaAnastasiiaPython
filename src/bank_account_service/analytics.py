"""Banking analytics: Python baseline, NumPy vectorization, and LRU caching."""

from __future__ import annotations
from functools import lru_cache
import math
import random
import numpy as np
from numpy.typing import NDArray


def generate_balances(count: int, seed: int = 42) -> list[float]:
    """Generate deterministic sample account balances."""
    rng = random.Random(seed)
    return [round(rng.uniform(0.0, 50_000.0), 2) for _ in range(count)]


def statistics_python(values: list[float]) -> dict[str, float]:
    """Calculate summary statistics using standard Python loops."""
    count = len(values)
    total = 0.0
    minimum = values[0]
    maximum = values[0]
    for v in values:
        total += v
        if v < minimum:
            minimum = v
        if v > maximum:
            maximum = v
    average = total / count
    variance = sum((v - average) ** 2 for v in values) / count
    return {
        "total": total,
        "average": average,
        "minimum": minimum,
        "maximum": maximum,
        "std": math.sqrt(variance),
    }


def statistics_numpy(
    values: list[float] | NDArray[np.float64],
) -> dict[str, float]:
    """Calculate summary statistics using vectorized NumPy operations."""
    arr = np.asarray(values, dtype=np.float64)
    return {
        "total": float(arr.sum()),
        "average": float(arr.mean()),
        "minimum": float(arr.min()),
        "maximum": float(arr.max()),
        "std": float(arr.std()),
    }


def compute_account_risk(balance: float) -> float:
    """CPU-bound simulation of complex financial risk scoring."""
    val = balance + 1.0
    for _ in range(80):
        val = math.sin(val) ** 2 + math.cos(val) ** 2 + math.sqrt(abs(val) + 1.0)
    return val


def compute_risks_sequential(balances: list[float]) -> list[float]:
    """Sequentially compute risk scores for a list of balances."""
    return [compute_account_risk(b) for b in balances]


class BankStatisticsCache:
    """Demonstrates lru_cache with version-based cache invalidation."""

    def __init__(self, balances: list[float]) -> None:
        self._balances = list(balances)
        self._version = 0

    def deposit_to_first(self, amount: float) -> None:
        """Update first balance and invalidate cache by incrementing version."""
        self._balances[0] += amount
        self._version += 1

    def get_summary(self) -> dict[str, float]:
        """Return cached summary statistics for the current version."""
        return self._cached_summary(self._version)

    @lru_cache(maxsize=32)
    def _cached_summary(self, version: int) -> dict[str, float]:
        _ = version
        return statistics_python(self._balances)