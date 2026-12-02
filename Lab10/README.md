# Bank Account Service (Variant 4)

Production-oriented REST API service for managing bank clients, accounts, deposits, withdrawals, transaction history, and atomic transfers.

## Features
- Client and bank account management (`SQLite` + `SQLAlchemy 2.0`)
- Deposits, withdrawals (no negative balance), atomic transfers, and transaction history
- FastAPI REST API with OpenAPI/Swagger (`/docs`) and `/health` endpoint
- Environment-based configuration (`pydantic-settings`) without secrets in Git
- Packaging (`wheel` + `sdist`), Docker containerization, and GitHub Actions CI

## Installation
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"