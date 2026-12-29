import csv
import io
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi import Path as PathParam
from fastapi.responses import FileResponse

from . import db
from .models import (
    MAX_QUERY_LENGTH,
    BudgetIn,
    BudgetOut,
    BudgetStatus,
    Category,
    CategoryTotal,
    ExpenseIn,
    ExpenseOut,
    check_month,
)

STATIC = Path(__file__).parent / "static"

# SQLite integers are signed 64-bit; larger ids would raise OverflowError.
ExpenseId = Annotated[int, PathParam(ge=1, le=2**63 - 1)]


def month_param(
    month: Annotated[
        str | None, Query(description="Month in YYYY-MM format (01-12), e.g. 2026-12")
    ] = None,
) -> str | None:
    try:
        return check_month(month)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


MonthQuery = Annotated[str | None, Depends(month_param)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_schema()
    yield


app = FastAPI(title="Expense tracker", lifespan=lifespan)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.post("/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(expense: ExpenseIn):
    return db.insert_expense(
        expense.amount_paise, expense.category.value, expense.date, expense.description
    )


@app.get("/expenses", response_model=list[ExpenseOut])
def get_expenses(
    month: MonthQuery,
    q: Annotated[
        str | None,
        Query(
            max_length=MAX_QUERY_LENGTH,
            description="Find expenses whose description contains this text, ignoring case",
        ),
    ] = None,
):
    return db.list_expenses(month, q)


# Declared before /expenses/{id} so "totals" is not parsed as an id.
@app.get("/expenses/totals", response_model=list[CategoryTotal])
def get_totals(month: MonthQuery):
    return db.category_totals(month)


@app.put("/expenses/{expense_id}", response_model=ExpenseOut)
def edit_expense(expense_id: ExpenseId, expense: ExpenseIn):
    updated = db.update_expense(
        expense_id,
        expense.amount_paise,
        expense.category.value,
        expense.date,
        expense.description,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return updated


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def csv_safe(text: str) -> str:
    """Stop spreadsheets from running a cell that starts like a formula."""
    return "'" + text if text.startswith(FORMULA_PREFIXES) else text


@app.get("/expenses/export")
def export_expenses(month: MonthQuery):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(["date", "category", "amount", "description"])
    for e in db.list_expenses(month):
        rupees, paise = divmod(e["amount_paise"], 100)  # integer math, no floats
        writer.writerow(
            [e["date"], e["category"], f"{rupees}.{paise:02d}", csv_safe(e["description"])]
        )
    filename = f"expenses-{month}.csv" if month else "expenses.csv"
    return Response(
        content="\ufeff" + buf.getvalue(),  # BOM so Excel reads UTF-8 (₹, Devanagari)
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.delete("/expenses/{expense_id}", status_code=204)
def remove_expense(expense_id: ExpenseId):
    if not db.delete_expense(expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")
    return Response(status_code=204)


@app.put("/budgets/{category}", response_model=BudgetOut)
def put_budget(category: Category, budget: BudgetIn):
    return db.set_budget(category.value, budget.budget_paise)


@app.get("/budgets", response_model=list[BudgetStatus])
def get_budgets(month: Annotated[str, Query(description="Month in YYYY-MM format")]):
    try:
        check_month(month)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return db.budget_status(month)
