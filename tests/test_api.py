"""Integration tests for Bank Account Service REST API, analytics, and concurrency."""

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport

from bank_account_service.analytics import (
    BankStatisticsCache,
    generate_balances,
    statistics_numpy,
    statistics_python,
)
from bank_account_service.api import app
from bank_account_service.config import Settings
from bank_account_service.external_api import fetch_accounts_summary
from bank_account_service.parallel import simulate_concurrent_balance_updates


def test_health_endpoint(client: TestClient) -> None:
    """Verify /health returns 200 OK."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_default_settings() -> None:
    """Verify default configuration settings."""
    settings = Settings()
    assert settings.app_env in {"development", "test", "production"}
    assert settings.log_level == "INFO"


def test_full_banking_flow(client: TestClient) -> None:
    """Verify client creation, accounts, deposit, withdraw, transfer, and history."""
    cid = client.post("/clients", json={"name": "Alice Koval"}).json()["id"]
    a1 = client.post(
        "/accounts",
        json={"account_number": "UA-1001", "client_id": cid, "balance": 1000.0},
    ).json()["id"]
    a2 = client.post(
        "/accounts",
        json={"account_number": "UA-1002", "client_id": cid, "balance": 200.0},
    ).json()["id"]

    assert (
        client.post(f"/accounts/{a1}/deposit", json={"amount": 500.0}).status_code
        == 200
    )
    assert (
        client.post(f"/accounts/{a1}/withdraw", json={"amount": 9999.0}).status_code
        == 400
    )

    tr = client.post(
        "/transfers",
        json={
            "from_account_number": "UA-1001",
            "to_account_number": "UA-1002",
            "amount": 300.0,
        },
    )
    assert tr.status_code == 200
    assert client.get(f"/accounts/{a1}").json()["balance"] == 1200.0
    assert client.get(f"/accounts/{a2}").json()["balance"] == 500.0
    assert client.get("/accounts/total-funds").json()["total_funds"] == 1700.0
    assert len(client.get(f"/accounts/{a1}/transactions").json()) == 2


@pytest.mark.asyncio
async def test_async_parallel_fetch(client: TestClient) -> None:
    """Verify concurrent account summary fetching via httpx.AsyncClient."""
    cid = client.post("/clients", json={"name": "Diana"}).json()["id"]
    a1 = client.post(
        "/accounts",
        json={"account_number": "UA-4001", "client_id": cid, "balance": 100.0},
    ).json()["id"]
    a2 = client.post(
        "/accounts",
        json={"account_number": "UA-4002", "client_id": cid, "balance": 200.0},
    ).json()["id"]

    transport = ASGITransport(app=app)
    summaries = await fetch_accounts_summary(
        "http://test", [a1, a2], max_concurrency=2, timeout=5.0, transport=transport
    )
    assert len(summaries) == 2
    assert summaries[0]["account"]["balance"] == 100.0
    assert summaries[1]["account"]["balance"] == 200.0


def test_analytics_cache_and_lock() -> None:
    """Verify NumPy parity, cache invalidation, and thread-safe Lock."""
    data = generate_balances(2_000)
    py_res = statistics_python(data)
    np_res = statistics_numpy(data)
    assert np_res["average"] == pytest.approx(py_res["average"], rel=1e-6)

    svc = BankStatisticsCache([100.0, 200.0])
    assert svc.get_summary()["total"] == 300.0
    svc.deposit_to_first(50.0)
    assert svc.get_summary()["total"] == 350.0

    actual, expected = simulate_concurrent_balance_updates(
        num_threads=4, ops_per_thread=50, use_lock=True
    )
    assert actual == expected
