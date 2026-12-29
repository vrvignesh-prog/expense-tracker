import pytest

from app.models import MAX_AMOUNT_PAISE, MONTH_ERROR
from tests.conftest import make


def test_set_budget_and_report(client):
    r = client.put("/budgets/Food", json={"budget_paise": 500000})
    assert r.status_code == 200
    assert r.json() == {"category": "Food", "budget_paise": 500000}
    client.post("/expenses", json=make(amount_paise=120000, category="Food", date="2026-12-05"))
    client.post("/expenses", json=make(amount_paise=99900, category="Food", date="2026-11-30"))
    rows = {b["category"]: b for b in client.get("/budgets?month=2026-12").json()}
    assert list(rows) == ["Food", "Travel", "Bills", "Shopping", "Other"]
    assert rows["Food"] == {
        "category": "Food",
        "budget_paise": 500000,
        "spent_paise": 120000,
        "remaining_paise": 380000,
    }


def test_set_budget_replaces_old_one(client):
    client.put("/budgets/Bills", json={"budget_paise": 1000})
    client.put("/budgets/Bills", json={"budget_paise": 2500})
    rows = {b["category"]: b for b in client.get("/budgets?month=2026-12").json()}
    assert rows["Bills"]["budget_paise"] == 2500


def test_over_budget_gives_negative_remaining(client):
    client.put("/budgets/Travel", json={"budget_paise": 1000})
    client.post("/expenses", json=make(amount_paise=1500, category="Travel"))
    rows = {b["category"]: b for b in client.get("/budgets?month=2026-12").json()}
    assert rows["Travel"]["remaining_paise"] == -500


def test_category_without_budget(client):
    client.post("/expenses", json=make(amount_paise=700, category="Other"))
    rows = {b["category"]: b for b in client.get("/budgets?month=2026-12").json()}
    assert rows["Other"] == {
        "category": "Other",
        "budget_paise": None,
        "spent_paise": 700,
        "remaining_paise": None,
    }


@pytest.mark.parametrize("amount", [0, -1, MAX_AMOUNT_PAISE + 1, 2**70, 12.5, "100", None])
def test_rejects_invalid_budget_amount(client, amount):
    r = client.put("/budgets/Food", json={"budget_paise": amount})
    assert r.status_code == 422


def test_accepts_maximum_budget(client):
    r = client.put("/budgets/Food", json={"budget_paise": MAX_AMOUNT_PAISE})
    assert r.status_code == 200


@pytest.mark.parametrize("bad", ["Games", "food", "Foo d"])
def test_rejects_unknown_category(client, bad):
    r = client.put(f"/budgets/{bad}", json={"budget_paise": 1000})
    assert r.status_code == 422


@pytest.mark.parametrize("bad", ["2026-13", "2026-1", "26-12", "abc", "٢٠٢٦-١٢", ""])
def test_rejects_invalid_month(client, bad):
    r = client.get("/budgets", params={"month": bad})
    assert r.status_code == 422
    assert MONTH_ERROR in r.text


def test_month_is_required(client):
    assert client.get("/budgets").status_code == 422
