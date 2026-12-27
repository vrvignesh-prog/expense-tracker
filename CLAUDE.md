# Expense tracker

A small web app to record and review personal expenses.

## Stack
- Python 3.13, FastAPI, pytest
- SQLite through the standard sqlite3 module
- One HTML page with plain JavaScript, no frontend framework

## Commands
- Create environment: python3 -m venv .venv
- Install: .venv/bin/python -m pip install -r requirements.txt
- Run: .venv/bin/python -m uvicorn app.main:app --reload
- Test: .venv/bin/python -m pytest

## Rules
- Store money as integer paise, never as a float. Show it in rupees.
- Every new endpoint needs a test.
- Never commit the database file.
- Never commit to main. Use a branch and a pull request.
- Never approve or merge a pull request. A person does that.
