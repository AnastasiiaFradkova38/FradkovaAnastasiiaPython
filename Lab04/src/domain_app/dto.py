from typing import Literal, TypedDict
from domain_app.models import Account, CurrentAccount, Customer, SavingsAccount
from domain_app.value_objects import Money


class AccountPayload(TypedDict):
    number: int
    owner_id: int
    owner_name: str
    owner_email: str
    balance: float
    currency: str
    account_type: Literal["current", "savings"]


def account_from_payload(payload: AccountPayload) -> Account:
    owner = Customer(
        id=payload["owner_id"],
        name=payload["owner_name"],
        email=payload["owner_email"],
    )
    balance = Money(amount=payload["balance"], currency=payload["currency"])
    if payload["account_type"] == "savings":
        return SavingsAccount(number=payload["number"], owner=owner, initial_balance=balance)
    return CurrentAccount(number=payload["number"], owner=owner, initial_balance=balance)