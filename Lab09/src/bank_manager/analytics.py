from __future__ import annotations
from functools import lru_cache
import math
import random
import numpy as np


def generate_balances(count: int, seed: int = 42) -> list[float]:
    rng = random.Random(seed)
    return [round(rng.uniform(0.0, 50_000.0), 2) for _ in range(count)]


def statistics_python(values: list[float]) -> dict[str, float]:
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


def statistics_numpy(values: list[float] | np.ndarray) -> dict[str, float]:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "total": float(arr.sum()),
        "average": float(arr.mean()),
        "minimum": float(arr.min()),
        "maximum": float(arr.max()),
        "std": float(arr.std()),
    }


def compute_account_risk(balance: float) -> float:
    """CPU-bound simulation of complex financial risk/interest scoring."""
    val = balance + 1.0
    for _ in range(80):
        val = math.sin(val) ** 2 + math.cos(val) ** 2 + math.sqrt(abs(val) + 1.0)
    return val


def compute_risks_sequential(balances: list[float]) -> list[float]:
    return [compute_account_risk(b) for b in balances]


class BankStatisticsCache:
    """Demonstrates lru_cache with version-based cache invalidation."""

    def __init__(self, balances: list[float]) -> None:
        self._balances = list(balances)
        self._version = 0

    @property
    def version(self) -> int:
        return self._version

    def deposit_to_first(self, amount: float) -> None:
        self._balances[0] += amount
        self._version += 1  # Invalidate cache by incrementing version

    def get_summary(self) -> dict[str, float]:
        return self._cached_summary(self._version)

    @lru_cache(maxsize=32)
    def _cached_summary(self, version: int) -> dict[str, float]:
        _ = version
        return statistics_python(self._balances)