"""Async HTTP client with Task, gather, Semaphore, timeout, and retry."""

import asyncio
from typing import Any

import httpx


async def fetch_with_retry(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    url: str,
    *,
    attempts: int = 3,
    backoff_base: float = 0.2,
) -> Any:
    """Fetch JSON from URL with concurrency limit and retry backoff."""
    async with semaphore:
        for attempt in range(1, attempts + 1):
            try:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
            except (httpx.RequestError, httpx.HTTPStatusError):
                if attempt == attempts:
                    raise
                await asyncio.sleep(backoff_base * attempt)
    raise RuntimeError("Unexpected retry exit")


async def fetch_accounts_summary(
    base_url: str,
    account_ids: list[int],
    *,
    max_concurrency: int = 3,
    timeout: float = 5.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Concurrently fetch account details and transactions for multiple IDs."""
    semaphore = asyncio.Semaphore(max_concurrency)

    async def _load_one(client: httpx.AsyncClient, account_id: int) -> dict[str, Any]:
        account_task = asyncio.create_task(
            fetch_with_retry(client, semaphore, f"{base_url}/accounts/{account_id}")
        )
        tx_task = asyncio.create_task(
            fetch_with_retry(
                client, semaphore, f"{base_url}/accounts/{account_id}/transactions"
            )
        )
        account_data, tx_data = await asyncio.gather(account_task, tx_task)
        return {"account": account_data, "transactions": tx_data}

    async with httpx.AsyncClient(timeout=timeout, transport=transport) as client:
        tasks = [
            asyncio.create_task(_load_one(client, acc_id)) for acc_id in account_ids
        ]
        return list(await asyncio.wait_for(asyncio.gather(*tasks), timeout=timeout))
