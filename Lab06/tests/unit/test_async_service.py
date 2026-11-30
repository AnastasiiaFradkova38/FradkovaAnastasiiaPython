from unittest.mock import AsyncMock
import pytest
from bank_app.models import Money
from bank_app.services import AsyncCurrencyConverter


@pytest.mark.asyncio
async def test_convert_usd_to_uah_success() -> None:
    client = AsyncMock()
    client.fetch_rate.return_value = 41.5
    converter = AsyncCurrencyConverter(client)

    result = await converter.convert_to_uah(Money(100.0, "USD"))
    assert result == Money(4150.0, "UAH")
    client.fetch_rate.assert_awaited_once_with("USD")


@pytest.mark.asyncio
async def test_convert_uah_skips_network_call() -> None:
    client = AsyncMock()
    converter = AsyncCurrencyConverter(client)

    result = await converter.convert_to_uah(Money(500.0, "UAH"))
    assert result == Money(500.0, "UAH")
    client.fetch_rate.assert_not_awaited()


@pytest.mark.asyncio
async def test_convert_network_failure() -> None:
    client = AsyncMock()
    client.fetch_rate.side_effect = TimeoutError("API timeout")
    converter = AsyncCurrencyConverter(client)

    with pytest.raises(TimeoutError, match="timeout"):
        await converter.convert_to_uah(Money(50.0, "EUR"))