import sqlite3   # Built into Python, nothing to install
import os

# Where the database file lives. It comes from config.py, so it can be
# changed with the DATABASE_PATH setting without touching the code.
from config import DATABASE_PATH


def get_connection():
    """Open a connection to the database file."""
    # Make sure the folder for the database file exists
    folder = os.path.dirname(DATABASE_PATH)
    if folder and not os.path.exists(folder):
        os.makedirs(folder)

    connection = sqlite3.connect(DATABASE_PATH)
    # This lets us read columns by name, like row["amount"]
    connection.row_factory = sqlite3.Row
    return connection


def create_table():
    """Create the transactions table if it does not exist yet."""
    connection = get_connection()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            amount               REAL NOT NULL,
            date                 TEXT NOT NULL,
            time                 TEXT NOT NULL,
            category             TEXT NOT NULL,
            payment_method       TEXT NOT NULL,
            location             TEXT NOT NULL,
            anomaly_score        REAL,
            status               TEXT,
            reasons              TEXT,
            confirmed_legitimate INTEGER NOT NULL DEFAULT 0
        )
    """)

    # An older database.db may not have the newest column yet.
    # Look at the existing columns and add the missing one.
    existing_columns = []
    for column in connection.execute("PRAGMA table_info(transactions)").fetchall():
        existing_columns.append(column["name"])

    if "confirmed_legitimate" not in existing_columns:
        connection.execute(
            "ALTER TABLE transactions "
            "ADD COLUMN confirmed_legitimate INTEGER NOT NULL DEFAULT 0"
        )

    connection.commit()
    connection.close()


# ---------- C = CREATE ----------
def add_transaction(amount, date, time, category, payment_method, location,
                    anomaly_score=None, status=None, reasons=None):
    """Insert a new transaction and return its new ID."""
    connection = get_connection()
    cursor = connection.execute(
        """
        INSERT INTO transactions
            (amount, date, time, category, payment_method, location,
             anomaly_score, status, reasons)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (amount, date, time, category, payment_method, location,
         anomaly_score, status, reasons),
    )
    connection.commit()
    new_id = cursor.lastrowid   # the ID the database just gave this row
    connection.close()
    return new_id


# ---------- R = READ ----------
def get_all_transactions():
    """Return every transaction as a list of dictionaries, newest first."""
    connection = get_connection()
    rows = connection.execute(
        "SELECT * FROM transactions ORDER BY date DESC, time DESC"
    ).fetchall()
    connection.close()
    # Convert each row into a normal Python dictionary
    return [dict(row) for row in rows]


def get_transaction(transaction_id):
    """Return one transaction (as a dictionary) or None if not found."""
    connection = get_connection()
    row = connection.execute(
        "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()
    connection.close()
    if row is None:
        return None
    return dict(row)


# ---------- U = UPDATE ----------
def update_transaction_result(transaction_id, anomaly_score, status, reasons):
    """Save the anomaly result for an existing transaction."""
    connection = get_connection()
    connection.execute(
        """
        UPDATE transactions
        SET anomaly_score = ?, status = ?, reasons = ?
        WHERE id = ?
        """,
        (anomaly_score, status, reasons, transaction_id),
    )
    connection.commit()
    connection.close()


def update_transaction(transaction_id, amount, date, time, category,
                       payment_method, location,
                       anomaly_score, status, reasons):
    """
    Change every detail of a transaction and save its new analysis.
    Any earlier "confirmed legitimate" mark is cleared, because the
    transaction is no longer the one the user confirmed.
    """
    connection = get_connection()
    connection.execute(
        """
        UPDATE transactions
        SET amount = ?, date = ?, time = ?, category = ?,
            payment_method = ?, location = ?,
            anomaly_score = ?, status = ?, reasons = ?,
            confirmed_legitimate = 0
        WHERE id = ?
        """,
        (amount, date, time, category, payment_method, location,
         anomaly_score, status, reasons, transaction_id),
    )
    connection.commit()
    connection.close()


def set_legitimate(transaction_id, is_legitimate):
    """Mark a transaction as confirmed legitimate (1) or not (0)."""
    connection = get_connection()
    connection.execute(
        "UPDATE transactions SET confirmed_legitimate = ? WHERE id = ?",
        (1 if is_legitimate else 0, transaction_id),
    )
    connection.commit()
    connection.close()


# ---------- D = DELETE ----------
def delete_transaction(transaction_id):
    """Remove one transaction."""
    connection = get_connection()
    connection.execute(
        "DELETE FROM transactions WHERE id = ?", (transaction_id,)
    )
    connection.commit()
    connection.close()


def delete_all_transactions():
    """Remove every transaction and restart the ID numbering at 1."""
    connection = get_connection()
    connection.execute("DELETE FROM transactions")
    # AUTOINCREMENT remembers the last ID in a hidden table.
    # Clearing that entry makes the next transaction get ID 1 again.
    connection.execute("DELETE FROM sqlite_sequence WHERE name = 'transactions'")
    connection.commit()
    connection.close()


# ---------- Quick self-test ----------
# This block runs ONLY when you type: python database.py
if __name__ == "__main__":
    create_table()
    print("Table ready.")

    new_id = add_transaction(250, "2026-10-06", "13:30", "Food", "UPI", "Mumbai")
    print("Added transaction with ID:", new_id)

    print("Read it back:", get_transaction(new_id))

    update_transaction_result(new_id, 12.5, "Normal", "Looks like usual spending.")
    print("After update:", get_transaction(new_id))

    delete_transaction(new_id)
    print("After delete:", get_transaction(new_id))
    print("All transactions now:", get_all_transactions())