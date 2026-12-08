# Bank Account Service (Variant 4)

Production-oriented REST API service for managing bank clients, accounts, deposits, withdrawals, transaction history, atomic transfers, analytics, and profiling.

## Features
- Client and bank account management (`SQLite` + `SQLAlchemy 2.0` + `sqlite3` DB-API)
- Deposits, withdrawals (no negative balance), atomic transfers with rollback, and transaction history
- FastAPI REST API with OpenAPI/Swagger (`/docs`) and `/health` endpoint
- Async HTTP client (`httpx.AsyncClient` + `asyncio.Task` + `gather` + `Semaphore` + `retry`)
- Performance analytics (`NumPy` vectorization, `@lru_cache` with invalidation, `Lock`, `cProfile`, `tracemalloc`)
- Packaging (`wheel` + `sdist`), Docker containerization, and GitHub Actions CI

## Installation
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"