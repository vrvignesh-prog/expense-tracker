import sqlite3

import pytest

from app import db
from app.models import MONTH_ERROR
from tests.conftest import make


def test_index_serves_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_create_expense(client):
    r = client.post("/expenses", json=make())
    assert r.status_code == 201
    body = r.json()
    assert body["id"] >= 1
    assert body["amount_paise"] == 10000
    assert body["category"] == "Food"


@pytest.mark.parametrize("amount", [0, -1, -5000])
def test_rejects_zero_or_negative_amount(client, amount):
    assert client.post("/expenses", json=make(amount_paise=amount)).status_code == 422


@pytest.mark.parametrize("amount", [12.5, 100.01, "12.5"])
def test_rejects_decimal_paise(client, amount):
    assert client.post("/expenses", json=make(amount_paise=amount)).status_code == 422


@pytest.mark.parametrize("bad", ["2026-02-30", "2026-13-45", "27/12/2026", "", "2026-1-5"])
def test_rejects_invalid_date_with_clear_message(client, bad):
    r = client.post("/expenses", json=make(date=bad))
    assert r.status_code == 422
    assert "date must be a valid date in YYYY-MM-DD format" in r.text


@pytest.mark.parametrize("bad", ["Games", "food", ""])
def test_rejects_unknown_category(client, bad):
    assert client.post("/expenses", json=make(category=bad)).status_code == 422


def test_list_empty(client):
    r = client.get("/expenses")
    assert r.status_code == 200
    assert r.json() == []


def test_list_newest_first(client):
    a = client.post("/expenses", json=make(date="2026-12-01")).json()["id"]
    b = client.post("/expenses", json=make(date="2026-12-20")).json()["id"]
    c = client.post("/expenses", json=make(date="2026-12-20")).json()["id"]
    ids = [e["id"] for e in client.get("/expenses").json()]
    assert ids == [c, b, a]


def test_delete_expense(client):
    eid = client.post("/expenses", json=make()).json()["id"]
    assert client.delete(f"/expenses/{eid}").status_code == 204
    assert client.get("/expenses").json() == []


def test_delete_missing_returns_404(client):
    assert client.delete("/expenses/999").status_code == 404


def test_totals_per_category(client):
    client.post("/expenses", json=make(amount_paise=10000, category="Food"))
    client.post("/expenses", json=make(amount_paise=5050, category="Food"))
    client.post("/expenses", json=make(amount_paise=20000, category="Travel"))
    totals = {t["category"]: t["total_paise"] for t in client.get("/expenses/totals").json()}
    assert totals == {"Food": 15050, "Travel": 20000, "Bills": 0, "Shopping": 0, "Other": 0}


def test_totals_empty_shows_all_categories_as_zero(client):
    totals = client.get("/expenses/totals").json()
    assert [t["category"] for t in totals] == ["Food", "Travel", "Bills", "Shopping", "Other"]
    assert all(t["total_paise"] == 0 for t in totals)


def test_amount_round_trips_as_exact_integer(client):
    client.post("/expenses", json=make(amount_paise=12345))
    amount = client.get("/expenses").json()[0]["amount_paise"]
    assert amount == 12345 and isinstance(amount, int)


def test_strict_table_rejects_decimal_inserted_directly(client):
    conn = db.connect()
    try:
        with pytest.raises(sqlite3.Error):
            conn.execute(
                "INSERT INTO expenses (amount_paise, category, date) VALUES (12.5, 'Food', '2026-12-27')"
            )
    finally:
        conn.close()


def test_accepts_maximum_amount(client):
    r = client.post("/expenses", json=make(amount_paise=1_000_000_000))
    assert r.status_code == 201
    assert r.json()["amount_paise"] == 1_000_000_000


@pytest.mark.parametrize("amount", [1_000_000_001, 2**63, 10**30])
def test_rejects_amount_above_maximum(client, amount):
    r = client.post("/expenses", json=make(amount_paise=amount))
    assert r.status_code == 422
    assert "1000000000" in r.text


def test_totals_still_work_after_rejected_huge_amount(client):
    client.post("/expenses", json=make(amount_paise=10**30))
    client.post("/expenses", json=make(amount_paise=500, category="Bills"))
    totals = {t["category"]: t["total_paise"] for t in client.get("/expenses/totals").json()}
    assert totals["Bills"] == 500


def test_description_of_200_characters_is_accepted(client):
    r = client.post("/expenses", json=make(description="a" * 200))
    assert r.status_code == 201
    assert len(r.json()["description"]) == 200


def test_description_of_201_characters_is_rejected(client):
    assert client.post("/expenses", json=make(description="a" * 201)).status_code == 422


def _totals(client, **params):
    r = client.get("/expenses/totals", params=params)
    assert r.status_code == 200
    return {t["category"]: t["total_paise"] for t in r.json()}


def test_list_filtered_by_month(client):
    client.post("/expenses", json=make(date="2026-11-30"))
    dec = client.post("/expenses", json=make(date="2026-12-01")).json()["id"]
    client.post("/expenses", json=make(date="2027-01-01"))
    r = client.get("/expenses", params={"month": "2026-12"})
    assert r.status_code == 200
    assert [e["id"] for e in r.json()] == [dec]


def test_list_month_with_no_expenses_is_empty(client):
    client.post("/expenses", json=make(date="2026-12-15"))
    r = client.get("/expenses", params={"month": "2026-10"})
    assert r.status_code == 200
    assert r.json() == []


def test_totals_filtered_by_month(client):
    client.post("/expenses", json=make(amount_paise=1000, category="Food", date="2026-11-10"))
    client.post("/expenses", json=make(amount_paise=2500, category="Food", date="2026-12-05"))
    client.post("/expenses", json=make(amount_paise=4000, category="Travel", date="2026-12-20"))
    assert _totals(client, month="2026-12") == {
        "Food": 2500,
        "Travel": 4000,
        "Bills": 0,
        "Shopping": 0,
        "Other": 0,
    }


def test_totals_month_with_no_expenses_are_all_zero(client):
    client.post("/expenses", json=make(date="2026-12-15"))
    r = client.get("/expenses/totals", params={"month": "2026-10"})
    assert r.status_code == 200
    assert [t["category"] for t in r.json()] == ["Food", "Travel", "Bills", "Shopping", "Other"]
    assert all(t["total_paise"] == 0 for t in r.json())


def test_no_month_returns_all_months(client):
    client.post("/expenses", json=make(amount_paise=1000, date="2026-11-10"))
    client.post("/expenses", json=make(amount_paise=2000, date="2026-12-10"))
    assert len(client.get("/expenses").json()) == 2
    assert _totals(client)["Food"] == 3000


@pytest.mark.parametrize(
    "bad", ["2026-13", "2026-00", "2026-1", "12-2026", "2026-12-01", "abc", ""]
)
@pytest.mark.parametrize("path", ["/expenses", "/expenses/totals"])
def test_rejects_invalid_month(client, path, bad):
    assert client.get(path, params={"month": bad}).status_code == 422


@pytest.mark.parametrize("path", ["/expenses", "/expenses/totals", "/expenses/export"])
def test_invalid_month_error_is_clear(client, path):
    r = client.get(path, params={"month": "2026-13"})
    assert r.status_code == 422
    assert r.json()["detail"] == MONTH_ERROR


def test_edit_expense_replaces_all_fields(client):
    created = client.post("/expenses", json=make()).json()
    new = make(amount_paise=2550, category="Travel", date="2026-11-02", description="cab")
    r = client.put(f"/expenses/{created['id']}", json=new)
    assert r.status_code == 200
    assert r.json() == {"id": created["id"], **new}
    assert client.get("/expenses").json() == [r.json()]


def test_edit_leaves_other_expenses_alone(client):
    a = client.post("/expenses", json=make(description="a")).json()
    b = client.post("/expenses", json=make(description="b")).json()
    client.put(f"/expenses/{a['id']}", json=make(description="changed"))
    by_id = {e["id"]: e for e in client.get("/expenses").json()}
    assert by_id[b["id"]]["description"] == "b"
    assert by_id[a["id"]]["description"] == "changed"


def test_edit_missing_expense_returns_404(client):
    r = client.put("/expenses/999", json=make())
    assert r.status_code == 404


MAX_ID = 2**63 - 1  # largest id SQLite can store


@pytest.mark.parametrize("bad_id", [0, -1, MAX_ID + 1, 99999999999999999999])
def test_edit_out_of_range_id_returns_422(client, bad_id):
    assert client.put(f"/expenses/{bad_id}", json=make()).status_code == 422


@pytest.mark.parametrize("bad_id", [0, -1, MAX_ID + 1, 99999999999999999999])
def test_delete_out_of_range_id_returns_422(client, bad_id):
    assert client.delete(f"/expenses/{bad_id}").status_code == 422


def test_edit_and_delete_largest_valid_id_return_404_not_500(client):
    assert client.put(f"/expenses/{MAX_ID}", json=make()).status_code == 404
    assert client.delete(f"/expenses/{MAX_ID}").status_code == 404


def test_edit_missing_expense_with_invalid_body_returns_422(client):
    assert client.put("/expenses/999", json=make(amount_paise=0)).status_code == 422


@pytest.mark.parametrize("amount", [0, -1, 12.5, "12.5"])
def test_edit_rejects_bad_amount(client, amount):
    eid = client.post("/expenses", json=make()).json()["id"]
    assert client.put(f"/expenses/{eid}", json=make(amount_paise=amount)).status_code == 422


def test_edit_rejects_invalid_date_with_clear_message(client):
    eid = client.post("/expenses", json=make()).json()["id"]
    r = client.put(f"/expenses/{eid}", json=make(date="2026-02-30"))
    assert r.status_code == 422
    assert "date must be a valid date in YYYY-MM-DD format" in r.text


def test_edit_rejects_unknown_category_and_keeps_original(client):
    created = client.post("/expenses", json=make()).json()
    assert client.put(f"/expenses/{created['id']}", json=make(category="Games")).status_code == 422
    assert client.get("/expenses").json() == [created]


def test_export_csv(client):
    import csv, io

    client.post("/expenses", json=make(amount_paise=12550, description='Dinner, "special" place'))
    client.post(
        "/expenses", json=make(amount_paise=5, category="Travel", date="2026-11-02", description="")
    )
    r = client.get("/expenses/export")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    rows = export_rows(r)
    assert rows[0] == ["date", "category", "amount", "description"]
    assert ["2026-12-27", "Food", "125.50", 'Dinner, "special" place'] in rows
    assert ["2026-11-02", "Travel", "0.05", ""] in rows
    assert '"Dinner, ""special"" place"' in r.text  # properly quoted and escaped


def test_export_csv_month_filter(client):
    import csv, io

    client.post("/expenses", json=make(date="2026-12-27"))
    client.post("/expenses", json=make(date="2026-11-02", amount_paise=100))
    r = client.get("/expenses/export?month=2026-11")
    rows = export_rows(r)
    assert len(rows) == 2 and rows[1][0] == "2026-11-02"
    assert "expenses-2026-11.csv" in r.headers["content-disposition"]


def test_export_csv_empty_has_header_only(client):
    assert client.get("/expenses/export").text == BOM + HEADER + "\r\n"


BOM = "\ufeff"
HEADER = "date,category,amount,description"


def export_rows(r):
    import csv, io

    assert r.text.startswith(BOM)
    return list(csv.reader(io.StringIO(r.text[len(BOM) :])))


def test_export_csv_row_order_newest_first_then_highest_id(client):
    client.post("/expenses", json=make(date="2026-12-01", description="old"))
    client.post("/expenses", json=make(date="2026-12-20", description="same-day first"))
    client.post("/expenses", json=make(date="2026-12-20", description="same-day second"))
    rows = export_rows(client.get("/expenses/export"))
    assert [r[3] for r in rows[1:]] == ["same-day second", "same-day first", "old"]


def test_export_csv_filename_without_month(client):
    r = client.get("/expenses/export")
    assert 'filename="expenses.csv"' in r.headers["content-disposition"]


def test_export_csv_valid_month_with_no_rows_is_header_only(client):
    client.post("/expenses", json=make(date="2026-12-27"))
    r = client.get("/expenses/export?month=2026-01")
    assert r.status_code == 200
    assert r.text == BOM + HEADER + "\r\n"


@pytest.mark.parametrize(
    "desc", ["=1+1", "+1", "-1", "@SUM(A1)", "\tx", '=HYPERLINK("http://x","y")']
)
def test_export_csv_neutralises_formulas(client, desc):
    client.post("/expenses", json=make(description=desc))
    assert export_rows(client.get("/expenses/export"))[1][3] == "'" + desc


def test_export_csv_leaves_normal_descriptions_alone(client):
    client.post("/expenses", json=make(description="a-b = c"))
    assert export_rows(client.get("/expenses/export"))[1][3] == "a-b = c"


def test_export_csv_has_utf8_bom_and_keeps_unicode_and_newlines(client):
    desc = "चाय ₹20\nsecond line"
    client.post("/expenses", json=make(description=desc))
    r = client.get("/expenses/export")
    assert r.content.startswith(b"\xef\xbb\xbf")
    assert export_rows(r)[1][3] == desc


@pytest.mark.parametrize(
    "paise,shown", [(100, "1.00"), (99, "0.99"), (1, "0.01"), (1_000_000_000, "10000000.00")]
)
def test_export_csv_amount_formatting(client, paise, shown):
    client.post("/expenses", json=make(amount_paise=paise))
    assert export_rows(client.get("/expenses/export"))[1][2] == shown


@pytest.mark.parametrize("bad", ["2026-13", "abc", "2026-1", "٢٠٢٦-12"])
def test_export_csv_rejects_bad_month(client, bad):
    assert client.get(f"/expenses/export?month={bad}").status_code == 422


def _descriptions(client, **params):
    r = client.get("/expenses", params=params)
    assert r.status_code == 200
    return {e["description"] for e in r.json()}


def test_search_ignores_case_and_matches_part_of_description(client):
    client.post("/expenses", json=make(description="Lunch at CAFE"))
    client.post("/expenses", json=make(description="Taxi"))
    assert _descriptions(client, q="cafe") == {"Lunch at CAFE"}
    assert _descriptions(client, q="LUNCH AT") == {"Lunch at CAFE"}
    assert _descriptions(client, q="nothing") == set()


def test_search_ignores_case_for_non_ascii_text(client):
    client.post("/expenses", json=make(description="Café ÉCLAIR"))
    assert _descriptions(client, q="éclair") == {"Café ÉCLAIR"}


@pytest.mark.parametrize("q", ["%", "_", "50%", "a_c"])
def test_search_treats_percent_and_underscore_as_text(client, q):
    client.post("/expenses", json=make(description="50% off"))
    client.post("/expenses", json=make(description="a_c"))
    client.post("/expenses", json=make(description="abc"))
    expected = {d for d in ("50% off", "a_c", "abc") if q in d}
    assert _descriptions(client, q=q) == expected


def test_search_with_quote_is_safe(client):
    client.post("/expenses", json=make(description="it's"))
    assert _descriptions(client, q="'; DROP TABLE expenses; --") == set()
    assert _descriptions(client, q="it's") == {"it's"}


def test_search_empty_q_returns_everything(client):
    client.post("/expenses", json=make(description="a"))
    client.post("/expenses", json=make(description="b"))
    assert _descriptions(client, q="") == {"a", "b"}


def test_search_combines_with_month(client):
    client.post("/expenses", json=make(date="2026-12-05", description="Coffee"))
    client.post("/expenses", json=make(date="2026-11-05", description="coffee beans"))
    client.post("/expenses", json=make(date="2026-12-06", description="Rent"))
    assert _descriptions(client, q="COFFEE", month="2026-12") == {"Coffee"}
    assert _descriptions(client, q="coffee", month="2026-11") == {"coffee beans"}
    assert _descriptions(client, q="rent", month="2026-11") == set()


def test_search_length_limit(client):
    assert client.get("/expenses", params={"q": "a" * 200}).status_code == 200
    assert client.get("/expenses", params={"q": "a" * 201}).status_code == 422


def test_search_still_validates_month(client):
    r = client.get("/expenses", params={"q": "x", "month": "2026-13"})
    assert r.status_code == 422
    assert MONTH_ERROR in r.text
