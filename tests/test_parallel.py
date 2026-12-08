"""Tests for NumPy vectorization, parallel executors, caching, and Lock."""

import pytest

from bank_account_service.analytics import (
    BankStatisticsCache,
    compute_risks_sequential,
    generate_balances,
    statistics_numpy,
    statistics_python,
)
from bank_account_service.parallel import (
    compute_risks_processes,
    compute_risks_threads,
    simulate_concurrent_balance_updates,
)


def test_numpy_matches_python_statistics() -> None:
    """Verify NumPy statistics match Python baseline."""
    data = generate_balances(5_000)
    py_res = statistics_python(data)
    np_res = statistics_numpy(data)
    for key in ("total", "average", "minimum", "maximum", "std"):
        assert np_res[key] == pytest.approx(py_res[key], rel=1e-6)


def test_parallel_risk_matches_sequential() -> None:
    """Verify ThreadPoolExecutor and ProcessPoolExecutor match sequential output."""
    data = generate_balances(300)
    seq = compute_risks_sequential(data)
    assert compute_risks_threads(data, workers=2) == pytest.approx(seq)
    assert compute_risks_processes(data, workers=2, chunksize=50) == pytest.approx(seq)


def test_lock_prevents_race_condition() -> None:
    """Verify Lock guarantees exact balance under concurrent updates."""
    actual, expected = simulate_concurrent_balance_updates(
        num_threads=4, ops_per_thread=100, use_lock=True
    )
    assert actual == expected


def test_cache_invalidation_updates_total() -> None:
    """Verify cache invalidates when underlying balance changes."""
    svc = BankStatisticsCache([100.0, 200.0, 300.0])
    assert svc.get_summary()["total"] == 600.0
    svc.deposit_to_first(50.0)
    assert svc.get_summary()["total"] == 650.0
