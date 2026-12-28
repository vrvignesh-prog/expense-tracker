from app import db


def test_db_path_defaults_to_expenses_db_when_env_unset(monkeypatch):
    monkeypatch.delenv("EXPENSES_DB", raising=False)
    assert db.db_path() == "expenses.db"
