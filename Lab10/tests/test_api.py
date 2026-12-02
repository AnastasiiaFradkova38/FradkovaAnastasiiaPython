"""Integration tests for Bank Account Service REST API and configuration."""

from fastapi.testclient import TestClient
from bank_account_service.config import Settings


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