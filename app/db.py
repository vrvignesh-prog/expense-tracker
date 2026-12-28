"""All SQLite access lives here. No other module imports sqlite3."""

import os
import sqlite3

DEFAULT_DB = "expenses.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  category     TEXT    NOT NULL CHECK (category IN ('Food','Travel','Bills','Shopping','Other')),
  date         TEXT    NOT NULL,
  description  TEXT    NOT NULL DEFAULT ''
) STRICT;
"""

CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]


def db_path() -> str:
    return os.environ.get("EXPENSES_DB", DEFAULT_DB)


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_schema() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def insert_expense(amount_paise: int, category: str, date: str, description: str) -> dict:
    conn = connect()
    try:
        cur = conn.execute(
            "INSERT INTO expenses (amount_paise, category, date, description) VALUES (?, ?, ?, ?)",
            (amount_paise, category, date, description),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM expenses WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def list_expenses(month: str | None = None) -> list[dict]:
    """All expenses, or only those in month (YYYY-MM) when given."""
    conn = connect()
    try:
        if month is None:
            rows = conn.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM expenses WHERE substr(date, 1, 7) = ? ORDER BY date DESC, id DESC",
                (month,),
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_expense(
    expense_id: int, amount_paise: int, category: str, date: str, description: str
) -> dict | None:
    """Replace all fields of an expense. Returns the new row, or None if it does not exist."""
    conn = connect()
    try:
        cur = conn.execute(
            "UPDATE expenses SET amount_paise = ?, category = ?, date = ?, description = ? "
            "WHERE id = ?",
            (amount_paise, category, date, description, expense_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def delete_expense(expense_id: int) -> bool:
    conn = connect()
    try:
        cur = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def category_totals(month: str | None = None) -> list[dict]:
    """Totals for all five categories, 0 for those with no expenses.

    Limited to month (YYYY-MM) when given.
    """
    conn = connect()
    try:
        if month is None:
            rows = conn.execute(
                "SELECT category, SUM(amount_paise) AS total FROM expenses GROUP BY category"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT category, SUM(amount_paise) AS total FROM expenses "
                "WHERE substr(date, 1, 7) = ? GROUP BY category",
                (month,),
            ).fetchall()
        sums = {r["category"]: r["total"] for r in rows}
        return [{"category": c, "total_paise": sums.get(c, 0)} for c in CATEGORIES]
    finally:
        conn.close()
