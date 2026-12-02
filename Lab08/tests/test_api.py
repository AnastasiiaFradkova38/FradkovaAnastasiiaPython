from fastapi.testclient import TestClient
from httpx import ASGITransport
import pytest
from bank_manager.api import app
from bank_manager.external_api import fetch_accounts_summary


def test_root(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "running" in response.json()["message"]


def test_create_client_and_account_crud(client: TestClient) -> None:
    c_resp = client.post("/clients", json={"name": "Alice Koval"})
    assert c_resp.status_code == 201
    client_id = c_resp.json()["id"]

    # Create
    a_resp = client.post(
        "/accounts",
        json={"account_number": "UA-1001", "client_id": client_id, "balance": 1000.0},
    )
    assert a_resp.status_code == 201
    acc_id = a_resp.json()["id"]

    # Read + Query params
    list_resp = client.get(f"/accounts?client_id={client_id}&min_balance=500")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Update (PATCH)
    patch_resp = client.patch(f"/accounts/{acc_id}", json={"account_type": "savings"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["account_type"] == "savings"

    # Delete
    del_resp = client.delete(f"/accounts/{acc_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/accounts/{acc_id}").status_code == 404


def test_pydantic_validation_error(client: TestClient) -> None:
    resp = client.post(
        "/accounts",
        json={"account_number": "UA-BAD", "client_id": 1, "balance": -50.0},
    )
    assert resp.status_code == 422


def test_deposit_withdraw_and_insufficient_funds(client: TestClient) -> None:
    client_id = client.post("/clients", json={"name": "Bob"}).json()["id"]
    acc_id = client.post(
        "/accounts",
        json={"account_number": "UA-2001", "client_id": client_id, "balance": 500.0},
    ).json()["id"]

    dep = client.post(f"/accounts/{acc_id}/deposit", json={"amount": 250.0})
    assert dep.status_code == 200 and dep.json()["balance"] == 750.0

    wd = client.post(f"/accounts/{acc_id}/withdraw", json={"amount": 200.0})
    assert wd.status_code == 200 and wd.json()["balance"] == 550.0

    bad_wd = client.post(f"/accounts/{acc_id}/withdraw", json={"amount": 9999.0})
    assert bad_wd.status_code == 400

    txs = client.get(f"/accounts/{acc_id}/transactions").json()
    assert len(txs) == 2


def test_atomic_transfer_and_total_funds(client: TestClient) -> None:
    cid = client.post("/clients", json={"name": "Charlie"}).json()["id"]
    a1 = client.post(
        "/accounts", json={"account_number": "UA-3001", "client_id": cid, "balance": 1000.0}
    ).json()["id"]
    a2 = client.post(
        "/accounts", json={"account_number": "UA-3002", "client_id": cid, "balance": 200.0}
    ).json()["id"]

    tr = client.post(
        "/transfers",
        json={"from_account_number": "UA-3001", "to_account_number": "UA-3002", "amount": 300.0},
    )
    assert tr.status_code == 200
    assert client.get(f"/accounts/{a1}").json()["balance"] == 700.0
    assert client.get(f"/accounts/{a2}").json()["balance"] == 500.0
    assert client.get("/accounts/total-funds").json()["total_funds"] == 1200.0


@pytest.mark.asyncio
async def test_async_parallel_fetch_with_httpx_and_semaphore(client: TestClient) -> None:
    cid = client.post("/clients", json={"name": "Diana"}).json()["id"]
    a1 = client.post(
        "/accounts", json={"account_number": "UA-4001", "client_id": cid, "balance": 100.0}
    ).json()["id"]
    a2 = client.post(
        "/accounts", json={"account_number": "UA-4002", "client_id": cid, "balance": 200.0}
    ).json()["id"]
    client.post(f"/accounts/{a1}/deposit", json={"amount": 50.0})

    transport = ASGITransport(app=app)
    summaries = await fetch_accounts_summary(
        "http://test",
        [a1, a2],
        max_concurrency=2,
        timeout=5.0,
        transport=transport,
    )
    assert len(summaries) == 2
    assert summaries[0]["account"]["balance"] == 150.0
    assert len(summaries[0]["transactions"]) == 1
    assert summaries[1]["account"]["balance"] == 200.0