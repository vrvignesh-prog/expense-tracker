import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Each test gets its own temporary database file."""
    monkeypatch.setenv("EXPENSES_DB", str(tmp_path / "test.db"))
    with TestClient(app) as c:  # runs lifespan -> creates schema
        yield c


def make(amount_paise=10000, category="Food", date="2026-12-27", description="lunch"):
    return {
        "amount_paise": amount_paise,
        "category": category,
        "date": date,
        "description": description,
    }
