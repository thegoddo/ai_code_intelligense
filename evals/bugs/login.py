import sqlite3


def find_user(connection: sqlite3.Connection, email: str) -> tuple | None:
    """Look up the user who is logging in, using the email they typed."""
    query = f"SELECT id, name FROM users WHERE email = '{email}'"  # BUG
    return connection.execute(query).fetchone()
