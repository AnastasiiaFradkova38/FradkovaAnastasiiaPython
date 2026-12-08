"""Direct Python DB-API (sqlite3) parameterized query module."""

import sqlite3


def find_account_by_number_dbapi(
    database_path: str,
    account_number: str,
) -> tuple[str, str, float] | None:
    """Find an account and its owner name using a parameterized SQLite query."""
    with sqlite3.connect(database_path) as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT
                accounts.account_number,
                clients.name,
                accounts.balance
            FROM accounts
            JOIN clients ON accounts.client_id = clients.id
            WHERE accounts.account_number = ?
            """,
            (account_number,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return (str(row[0]), str(row[1]), float(row[2]))
