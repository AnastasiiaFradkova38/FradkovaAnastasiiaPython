from collections.abc import Generator
from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from bank_manager.database import SessionLocal, engine
from bank_manager.models import Account, Base
from bank_manager.repositories import AccountRepository, ClientRepository, TransactionRepository
from bank_manager.schemas import (
    AccountCreate,
    AccountResponse,
    AccountUpdate,
    AmountRequest,
    ClientCreate,
    ClientResponse,
    TotalFundsResponse,
    TransactionResponse,
    TransferRequest,
)
from bank_manager.services import BankService

Base.metadata.create_all(engine)

app = FastAPI(
    title="Bank Accounts REST API",
    description="Async REST API for Bank Accounts Management (Variant 4)",
    version="0.8.0",
)


def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Bank Accounts API is running"}


@app.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    data: ClientCreate,
    session: Session = Depends(get_session),
) -> ClientResponse:
    client = ClientRepository(session).add(data.name)
    return ClientResponse.model_validate(client)


@app.get("/accounts", response_model=list[AccountResponse])
async def list_accounts(
    client_id: int | None = Query(default=None, gt=0),
    min_balance: float | None = Query(default=None, ge=0.0),
    session: Session = Depends(get_session),
) -> list[Account]:
    stmt = select(Account)
    if client_id is not None:
        stmt = stmt.where(Account.client_id == client_id)
    if min_balance is not None:
        stmt = stmt.where(Account.balance >= min_balance)
    return list(session.scalars(stmt))


@app.get("/accounts/total-funds", response_model=TotalFundsResponse)
async def get_total_funds(session: Session = Depends(get_session)) -> TotalFundsResponse:
    return TotalFundsResponse(total_funds=BankService(session).get_total_funds())


@app.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    data: AccountCreate,
    session: Session = Depends(get_session),
) -> Account:
    if ClientRepository(session).get_by_id(data.client_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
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
    account_id: int,
    session: Session = Depends(get_session),
) -> Account:
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return account


@app.patch("/accounts/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    data: AccountUpdate,
    session: Session = Depends(get_session),
) -> Account:
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    account.account_type = data.account_type
    session.commit()
    session.refresh(account)
    return account


@app.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    session: Session = Depends(get_session),
) -> None:
    deleted = AccountRepository(session).delete(account_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")


@app.get("/accounts/{account_id}/transactions", response_model=list[TransactionResponse])
async def get_account_transactions(
    account_id: int,
    session: Session = Depends(get_session),
) -> list[TransactionResponse]:
    if AccountRepository(session).get_by_id(account_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    txs = TransactionRepository(session).get_by_account(account_id)
    return [TransactionResponse.model_validate(tx) for tx in txs]


@app.post("/accounts/{account_id}/deposit", response_model=AccountResponse)
async def deposit_to_account(
    account_id: int,
    data: AmountRequest,
    session: Session = Depends(get_session),
) -> Account:
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return BankService(session).deposit(account.account_number, data.amount)


@app.post("/accounts/{account_id}/withdraw", response_model=AccountResponse)
async def withdraw_from_account(
    account_id: int,
    data: AmountRequest,
    session: Session = Depends(get_session),
) -> Account:
    account = AccountRepository(session).get_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    try:
        return BankService(session).withdraw(account.account_number, data.amount)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@app.post("/transfers", status_code=status.HTTP_200_OK)
async def transfer_between_accounts(
    data: TransferRequest,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    try:
        BankService(session).transfer_money(
            data.from_account_number,
            data.to_account_number,
            data.amount,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"status": "transfer completed"}