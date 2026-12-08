"""Pydantic request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ClientCreate(BaseModel):
    """Payload for creating a client."""

    name: str = Field(min_length=2, max_length=120)


class ClientResponse(BaseModel):
    """Serialized client response."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class AccountCreate(BaseModel):
    """Payload for creating a bank account."""

    account_number: str = Field(min_length=3, max_length=32)
    client_id: int = Field(gt=0)
    balance: float = Field(default=0.0, ge=0.0)
    account_type: Literal["current", "savings"] = "current"


class AccountResponse(BaseModel):
    """Serialized bank account response."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    account_number: str
    balance: float
    account_type: str
    client_id: int


class AmountRequest(BaseModel):
    """Payload for deposit or withdrawal."""

    amount: float = Field(gt=0.0)


class TransferRequest(BaseModel):
    """Payload for transferring funds between accounts."""

    from_account_number: str = Field(min_length=3, max_length=32)
    to_account_number: str = Field(min_length=3, max_length=32)
    amount: float = Field(gt=0.0)


class TransactionResponse(BaseModel):
    """Serialized transaction history record."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    account_id: int
    operation: str
    amount: float
    created_at: datetime


class TotalFundsResponse(BaseModel):
    """Aggregated bank funds response."""

    total_funds: float
