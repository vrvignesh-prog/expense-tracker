from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse

from . import db
from .models import MONTH_PATTERN, CategoryTotal, ExpenseIn, ExpenseOut

STATIC = Path(__file__).parent / "static"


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
def get_expenses(month: str | None = Query(None, pattern=MONTH_PATTERN)):
    return db.list_expenses(month)


# Declared before /expenses/{id} so "totals" is not parsed as an id.
@app.get("/expenses/totals", response_model=list[CategoryTotal])
def get_totals(month: str | None = Query(None, pattern=MONTH_PATTERN)):
    return db.category_totals(month)


@app.put("/expenses/{expense_id}", response_model=ExpenseOut)
def edit_expense(expense_id: int, expense: ExpenseIn):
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


@app.delete("/expenses/{expense_id}", status_code=204)
def remove_expense(expense_id: int):
    if not db.delete_expense(expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")
    return Response(status_code=204)
