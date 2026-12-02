"""Entry point for the Bank Account Service REST API."""

import uvicorn
from bank_account_service.api import app


def main() -> None:
    """Start the local Uvicorn server."""
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()