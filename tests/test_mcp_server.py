import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from app.models import MONTH_ERROR
from mcp_server.server import category_totals, list_expenses, server
from tests.conftest import make


def totals_by_category(rows):
    return {row["category"]: row["total_paise"] for row in rows}


def test_list_expenses_returns_newest_first(client):
    client.post("/expenses", json=make(amount_paise=10000, date="2026-12-01", description="old"))
    client.post("/expenses", json=make(amount_paise=25050, date="2026-12-20", description="new"))
    rows = list_expenses()
    assert [r["description"] for r in rows] == ["new", "old"]
    assert rows[0]["amount_paise"] == 25050


def test_list_expenses_filters_by_month(client):
    client.post("/expenses", json=make(date="2026-11-15", description="nov"))
    client.post("/expenses", json=make(date="2026-12-15", description="dec"))
    rows = list_expenses("2026-12")
    assert [r["description"] for r in rows] == ["dec"]


def test_list_expenses_empty_month(client):
    client.post("/expenses", json=make(date="2026-12-15"))
    assert list_expenses("2026-01") == []


def test_list_expenses_empty_database(client):
    assert list_expenses() == []


@pytest.mark.parametrize(
    "bad", ["Dec", "2026-13", "2026-00", "2026-1", "12-2026", "2026-12-01", ""]
)
def test_list_expenses_rejects_invalid_month(client, bad):
    with pytest.raises(ToolError) as exc:
        list_expenses(bad)
    assert str(exc.value) == MONTH_ERROR


def test_category_totals_sums_paise_per_category(client):
    client.post("/expenses", json=make(amount_paise=10000, category="Food"))
    client.post("/expenses", json=make(amount_paise=5050, category="Food"))
    client.post("/expenses", json=make(amount_paise=70000, category="Travel"))
    totals = totals_by_category(category_totals())
    assert totals["Food"] == 15050
    assert totals["Travel"] == 70000


def test_category_totals_filters_by_month(client):
    client.post("/expenses", json=make(amount_paise=10000, category="Food", date="2026-11-10"))
    client.post("/expenses", json=make(amount_paise=30000, category="Food", date="2026-12-10"))
    assert totals_by_category(category_totals("2026-11"))["Food"] == 10000
    assert totals_by_category(category_totals("2026-12"))["Food"] == 30000


def test_category_totals_empty_month_is_all_zero(client):
    client.post("/expenses", json=make(date="2026-12-15"))
    totals = totals_by_category(category_totals("2026-01"))
    assert totals
    assert all(total == 0 for total in totals.values())


@pytest.mark.parametrize(
    "bad", ["Dec", "2026-13", "2026-00", "2026-1", "12-2026", "2026-12-01", ""]
)
def test_category_totals_rejects_invalid_month(client, bad):
    with pytest.raises(ToolError, match="YYYY-MM"):
        category_totals(bad)


@pytest.mark.parametrize("bad", ["２０２６-12", "٢٠٢٦-12"])
def test_month_rejects_non_ascii_digits(client, bad):
    with pytest.raises(ToolError) as exc:
        list_expenses(bad)
    assert str(exc.value) == MONTH_ERROR
    with pytest.raises(ToolError, match="YYYY-MM"):
        category_totals(bad)


def test_server_exposes_only_read_only_tools():
    tools = asyncio.run(server.list_tools())
    assert {t.name for t in tools} == {"list_expenses", "category_totals"}
