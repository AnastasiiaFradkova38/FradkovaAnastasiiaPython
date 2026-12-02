"""Entry point for the bank accounts REST API."""
import uvicorn

from bank_manager.api import app


def main() -> None:
    """Start the local API server."""
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()