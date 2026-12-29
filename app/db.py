"""All SQLite access lives here. No other module imports sqlite3."""

import os
import sqlite3

DEFAULT_DB = "expenses.db"

CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]
_CATEGORY_LIST = ",".join(f"'{c}'" for c in CATEGORIES)  # constants only, no user input

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS expenses (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  category     TEXT    NOT NULL CHECK (category IN ({_CATEGORY_LIST})),
  date         TEXT    NOT NULL,
  description  TEXT    NOT NULL DEFAULT ''
) STRICT;

CREATE TABLE IF NOT EXISTS budgets (
  category     TEXT    PRIMARY KEY CHECK (category IN ({_CATEGORY_LIST})),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0)
) STRICT;
"""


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


def list_expenses(month: str | None = None, q: str | None = None) -> list[dict]:
    """All expenses, or only those in month (YYYY-MM) when given.

    q keeps expenses whose description contains it, ignoring case. It is plain text:
    % and _ have no special meaning. Matching is done here, not with SQL LIKE, so that
    case folding works for non-ASCII text too.
    """
    conn = connect()
    try:
        if month is None:
            rows = conn.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM expenses WHERE substr(date, 1, 7) = ? ORDER BY date DESC, id DESC",
                (month,),
            ).fetchall()
        result = [dict(r) for r in rows]
        if q:
            needle = q.casefold()
            result = [e for e in result if needle in e["description"].casefold()]
        return result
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


def set_budget(category: str, amount_paise: int) -> dict:
    """Create or replace the monthly budget of a category."""
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO budgets (category, amount_paise) VALUES (?, ?) "
            "ON CONFLICT(category) DO UPDATE SET amount_paise = excluded.amount_paise",
            (category, amount_paise),
        )
        conn.commit()
        return {"category": category, "budget_paise": amount_paise}
    finally:
        conn.close()


def budget_status(month: str) -> list[dict]:
    """Budget, spent and remaining for all five categories in month (YYYY-MM)."""
    conn = connect()
    try:
        budgets = {
            r["category"]: r["amount_paise"]
            for r in conn.execute("SELECT category, amount_paise FROM budgets").fetchall()
        }
    finally:
        conn.close()
    spent = {t["category"]: t["total_paise"] for t in category_totals(month)}
    return [
        {
            "category": c,
            "budget_paise": budgets.get(c),
            "spent_paise": spent[c],
            "remaining_paise": budgets[c] - spent[c] if c in budgets else None,
        }
        for c in CATEGORIES
    ]
