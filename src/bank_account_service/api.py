"""FastAPI REST API for Bank Account Service."""

import logging
from collections.abc import Generator

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bank_account_service.config import configure_logging, get_settings
from bank_account_service.database import SessionLocal, engine
from bank_account_service.models import Account, Base
from bank_account_service.repositories import (
    AccountRepository,
    ClientRepository,
    TransactionRepository,
)
from bank_account_service.schemas import (
    AccountCreate,
    AccountResponse,
    AmountRequest,
    ClientCreate,
    ClientResponse,
    TotalFundsResponse,
    TransactionResponse,
    TransferRequest,
)
from bank_account_service.services import BankService

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

Base.metadata.create_all(engine)

app = FastAPI(
    title=settings.app_name,
    description="Production-oriented REST API for Bank Account Management (Variant 4)",
    version="1.0.0",
)


def get_session() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@app.get("/health")
async def health() -> dict[str, str]:
    """Return service health status and active environment."""
    return {"status": "ok", "environment": settings.app_env}


@app.post(
    "/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED
)
async def create_client(
    data: ClientCreate, session: Session = Depends(get_session)
) -> ClientResponse:
    """Register a new bank client."""
    client = ClientRepository(session).add(data.name)
    logger.info("Created client id=%s", client.id)
    return ClientResponse.model_validate(client)


@app.get("/accounts", response_model=list[AccountResponse])
async def list_accounts(
    client_id: int | None = Query(default=None, gt=0),
    min_balance: float | None = Query(default=None, ge=0.0),
    session: Session = Depends(get_session),
) -> list[Account]:
    """List bank accounts with optional filtering."""
    stmt = select(Account)
    if client_id is not None:
        stmt = stmt.where(Account.client_id == client_id)
    if min_balance is not None:
        stmt = stmt.where(Account.balance >= min_balance)
    return list(session.scalars(stmt))


@app.get("/accounts/total-funds", response_model=TotalFundsResponse)
async def get_total_funds(
    session: Session = Depends(get_session),
) -> TotalFundsResponse:
    """Calculate total funds across all accounts."""
    return TotalFundsResponse(total_funds=BankService(session).get_total_funds())


@app.post(
    "/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED
)
async def create_account(
    data: AccountCreate, session: Session = Depends(get_session)
) -> Account:
    """Open a new bank account."""
    if ClientRepository(session).get_by_id(data.client_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Client not found"
        )
    account = Account(
        account_number=data.account_number,
        client_id=data.client_id,
        balance=data.balance,
        account_type=data.account_type,
    )
    try:
        return AccountRepository(session).add(account)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account number already exists",
        ) from exc


@app.get("/accounts/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int, session: Session = Depends(get_session)
) -> Account:
    """Retrieve account details by ID."""
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        )
    return account


@app.get(
    "/accounts/{account_id}/transactions", response_model=list[TransactionResponse]
)
async def get_account_transactions(
    account_id: int, session: Session = Depends(get_session)
) -> list[TransactionResponse]:
    """Retrieve transaction history for an account."""
    if AccountRepository(session).get_by_id(account_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        )
    txs = TransactionRepository(session).get_by_account(account_id)
    return [TransactionResponse.model_validate(tx) for tx in txs]


@app.post("/accounts/{account_id}/deposit", response_model=AccountResponse)
async def deposit_to_account(
    account_id: int, data: AmountRequest, session: Session = Depends(get_session)
) -> Account:
    """Deposit funds into an account."""
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        )
    return BankService(session).deposit(account.account_number, data.amount)


@app.post("/accounts/{account_id}/withdraw", response_model=AccountResponse)
async def withdraw_from_account(
    account_id: int, data: AmountRequest, session: Session = Depends(get_session)
) -> Account:
    """Withdraw funds from an account."""
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        )
    try:
        return BankService(session).withdraw(account.account_number, data.amount)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@app.post("/transfers", status_code=status.HTTP_200_OK)
async def transfer_between_accounts(
    data: TransferRequest, session: Session = Depends(get_session)
) -> dict[str, str]:
    """Atomically transfer funds between two accounts."""
    try:
        BankService(session).transfer_money(
            data.from_account_number, data.to_account_number, data.amount
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return {"status": "transfer completed"}
