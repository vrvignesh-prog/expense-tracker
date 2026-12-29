import re
from datetime import date as date_cls
from enum import Enum

from pydantic import BaseModel, Field, StrictInt, field_validator


class Category(str, Enum):
    Food = "Food"
    Travel = "Travel"
    Bills = "Bills"
    Shopping = "Shopping"
    Other = "Other"


MAX_AMOUNT_PAISE = 1_000_000_000  # 1 crore rupees

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_ERROR = "date must be a valid date in YYYY-MM-DD format"

MONTH_RE = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")  # [0-9]: \d would accept non-ASCII digits
MONTH_ERROR = "month must be in YYYY-MM format (01-12), for example 2026-12"


def check_month(month: str | None) -> str | None:
    """Shared month check for the API and the MCP server. Raises ValueError."""
    if month is not None and not MONTH_RE.fullmatch(month):
        raise ValueError(MONTH_ERROR)
    return month


MAX_QUERY_LENGTH = 200  # longest accepted search text for GET /expenses?q=


class ExpenseIn(BaseModel):
    amount_paise: StrictInt = Field(gt=0, le=MAX_AMOUNT_PAISE)
    category: Category
    date: str
    description: str = Field(default="", max_length=200)

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        if not DATE_RE.match(v):
            raise ValueError(DATE_ERROR)
        try:
            date_cls.fromisoformat(v)
        except ValueError:
            raise ValueError(DATE_ERROR)
        return v


class ExpenseOut(BaseModel):
    id: int
    amount_paise: int
    category: Category
    date: str
    description: str


class CategoryTotal(BaseModel):
    category: Category
    total_paise: int


class BudgetIn(BaseModel):
    budget_paise: StrictInt = Field(gt=0, le=MAX_AMOUNT_PAISE)


class BudgetOut(BaseModel):
    category: Category
    budget_paise: int


class BudgetStatus(BaseModel):
    category: Category
    budget_paise: int | None  # None: no budget set for this category
    spent_paise: int
    remaining_paise: int | None  # negative when over budget; None when there is no budget
