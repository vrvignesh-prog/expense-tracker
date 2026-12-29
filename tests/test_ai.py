from datetime import date

import pytest

from ai import parse_expense
from app.models import ExpenseIn
from evals.run import grade

TODAY = date(2026, 12, 29)


@pytest.fixture
def fake_claude(monkeypatch):
    """Replace ask_claude so that no test calls Claude. Returns the calls it received."""
    calls = []
    answer = {
        "is_expense": True,
        "amount_paise": 25000,
        "category": "Food",
        "date": "2026-12-29",
        "description": "lunch",
    }

    def fake(text, today):
        calls.append((text, today))
        return dict(answer)

    monkeypatch.setattr(parse_expense, "ask_claude", fake)
    fake.answer = answer
    fake.calls = calls
    return fake


def test_parse_returns_checked_expense(fake_claude):
    expense = parse_expense.parse("Lunch 250", TODAY)
    assert isinstance(expense, ExpenseIn)
    assert expense.amount_paise == 25000
    assert expense.category == "Food"
    assert expense.date == "2026-12-29"
    assert expense.description == "lunch"
    assert fake_claude.calls == [("Lunch 250", TODAY)]


def test_parse_returns_none_when_not_an_expense(fake_claude):
    fake_claude.answer["is_expense"] = False
    assert parse_expense.parse("hello", TODAY) is None


def test_parse_turns_missing_description_into_empty_string(fake_claude):
    fake_claude.answer["description"] = None
    assert parse_expense.parse("Lunch 250", TODAY).description == ""


def test_parse_cuts_long_text_to_500_characters(fake_claude):
    parse_expense.parse("x" * 800, TODAY)
    assert len(fake_claude.calls[0][0]) == 500


def test_parse_uses_todays_date_by_default(fake_claude):
    parse_expense.parse("Lunch 250")
    assert fake_claude.calls[0][1] == date.today()


def test_parse_rejects_an_invalid_answer(fake_claude):
    fake_claude.answer["amount_paise"] = None
    with pytest.raises(ValueError):
        parse_expense.parse("bought vegetables", TODAY)


def test_parse_passes_on_claude_errors(monkeypatch):
    def broken(text, today):
        raise RuntimeError("no answer from Claude")

    monkeypatch.setattr(parse_expense, "ask_claude", broken)
    with pytest.raises(RuntimeError):
        parse_expense.parse("Lunch 250", TODAY)


EXPECT = {"amount_paise": 25000, "category": "Food", "date": "2026-12-29"}


@pytest.fixture
def expense():
    return ExpenseIn(amount_paise=25000, category="Food", date="2026-12-29", description="lunch")


def test_grade_passes_when_all_fields_match(expense):
    assert grade(expense, EXPECT) == []


def test_grade_lists_each_wrong_field(expense):
    wrong = grade(expense, {**EXPECT, "amount_paise": 100, "category": "Bills"})
    assert wrong == [
        "amount_paise: got 25000, expected 100",
        "category: got Food, expected Bills",
    ]


def test_grade_compares_only_the_expected_fields(expense):
    assert grade(expense, {"category": "Food"}) == []


def test_grade_passes_when_none_is_expected_and_none_returned():
    assert grade(None, None) == []


def test_grade_fails_when_an_expense_is_returned_but_none_expected(expense):
    assert grade(expense, None) == ["is_expense"]


def test_grade_fails_when_none_is_returned_but_an_expense_expected():
    assert grade(None, EXPECT) == ["is_expense"]
