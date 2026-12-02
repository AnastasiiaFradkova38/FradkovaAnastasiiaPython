from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ClientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class AccountCreate(BaseModel):
    account_number: str = Field(min_length=3, max_length=32)
    client_id: int = Field(gt=0)
    balance: float = Field(default=0.0, ge=0.0)
    account_type: Literal["current", "savings"] = "current"


class AccountUpdate(BaseModel):
    account_type: Literal["current", "savings"]


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    account_number: str
    balance: float
    account_type: str
    client_id: int


class AmountRequest(BaseModel):
    amount: float = Field(gt=0.0)


class TransferRequest(BaseModel):
    from_account_number: str = Field(min_length=3, max_length=32)
    to_account_number: str = Field(min_length=3, max_length=32)
    amount: float = Field(gt=0.0)


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    account_id: int
    operation: str
    amount: float
    created_at: datetime


class TotalFundsResponse(BaseModel):
    total_funds: float