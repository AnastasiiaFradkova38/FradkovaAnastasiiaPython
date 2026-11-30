from reliable_importer.exceptions import RecordValidationError
from reliable_importer.models import AccountRecord

ALLOWED_OPERATIONS = ("deposit", "withdraw")


def parse_account_record(row: dict[str, str], *, line_number: int) -> AccountRecord:
    try:
        account_number = int(row["account_number"])
    except (KeyError, TypeError, ValueError) as error:
        raise RecordValidationError(
            "Invalid account number",
            line_number=line_number,
            field="account_number",
        ) from error

    if account_number <= 0:
        raise RecordValidationError(
            "Account number must be positive",
            line_number=line_number,
            field="account_number",
        )

    client = (row.get("client") or "").strip()
    if not client:
        raise RecordValidationError(
            "Client name is empty",
            line_number=line_number,
            field="client",
        )

    try:
        balance = float(row["balance"])
    except (KeyError, TypeError, ValueError) as error:
        raise RecordValidationError(
            "Balance must be numeric",
            line_number=line_number,
            field="balance",
        ) from error

    if balance < 0:
        raise RecordValidationError(
            "Initial balance cannot be negative",
            line_number=line_number,
            field="balance",
        )

    operation = (row.get("operation") or "").strip().lower()
    if operation not in ALLOWED_OPERATIONS:
        raise RecordValidationError(
            f"Unsupported operation (allowed: {ALLOWED_OPERATIONS})",
            line_number=line_number,
            field="operation",
        )

    try:
        amount = float(row["amount"])
    except (KeyError, TypeError, ValueError) as error:
        raise RecordValidationError(
            "Amount must be numeric",
            line_number=line_number,
            field="amount",
        ) from error

    if amount <= 0:
        raise RecordValidationError(
            "Amount must be positive",
            line_number=line_number,
            field="amount",
        )

    final_balance = round(balance + amount, 2) if operation == "deposit" else round(balance - amount, 2)
    if final_balance < 0:
        raise RecordValidationError(
            "Operation results in negative balance",
            line_number=line_number,
            field="amount",
        )

    return AccountRecord(
        account_number=account_number,
        client=client,
        initial_balance=balance,
        operation=operation,
        amount=amount,
        final_balance=final_balance,
    )