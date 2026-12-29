# Expense tracker

A small web app to record and review personal expenses. You add an expense with an amount in rupees, a category and a date, then review the list and the totals per category for any month.

The app is a FastAPI backend backed by SQLite, with one HTML page and plain JavaScript. There is no frontend framework or build step. A read-only MCP server lets Claude Code query the same data.

## What it does

- **Add an expense**: amount (in rupees, up to 2 decimals), category (Food, Travel, Bills, Shopping or Other), date and an optional description.
- **Review expenses**: a list, newest first, filtered to one month or shown for all months.
- **Totals**: the amount spent in each category for the selected month, or across all months.
- **Delete an expense** from the list.

Money is stored as integer paise (1 rupee = 100 paise) and never as a float. The API takes and returns paise, and the page shows rupees, for example `₹1,234.50`.

## Requirements

- Python 3.13
- Git
- The GitHub CLI (`gh`), only if you open pull requests from the command line

## Setup

Run these from the project folder:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The requirements install FastAPI, uvicorn, pytest, httpx, ruff and the MCP SDK.

## Run the app

```sh
.venv/bin/python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> in a browser. The first start creates `expenses.db` in the project folder. Uvicorn reloads the server when you change code.

To use a different database file, set `EXPENSES_DB`:

```sh
EXPENSES_DB=demo.db .venv/bin/python -m uvicorn app.main:app --reload --port 8001
```

If `EXPENSES_DB` is not set, the app uses `expenses.db`.

### API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | The web page |
| `POST` | `/expenses` | Add an expense. Returns `201`. |
| `GET` | `/expenses?month=YYYY-MM` | List expenses, newest first. `month` is optional. |
| `GET` | `/expenses/totals?month=YYYY-MM` | Total in paise for each category. `month` is optional. |
| `DELETE` | `/expenses/{id}` | Delete an expense. Returns `204`, or `404` if it does not exist. |

Each expense looks like this:

```json
{"id": 1, "amount_paise": 12550, "category": "Food", "date": "2026-12-27", "description": "Lunch"}
```

## Run the tests

```sh
.venv/bin/python -m pytest
```

The tests use a temporary database for each test, so they never touch `expenses.db` or `demo.db`.

Every new endpoint needs a test. Tests live in `tests/`.

## Demo data

The `seed-demo` skill replaces `demo.db` with sample expenses from the current and previous month. Use it when you want data to look at.

In Claude Code, run:

```text
/seed-demo 50
```

Leave out the number to create 30 expenses. You can also run the script directly from the project folder:

```sh
.venv/bin/python .claude/skills/seed-demo/scripts/seed.py 50
```

The script deletes any existing `demo.db` before it writes the new data. To view the demo data:

```sh
EXPENSES_DB=demo.db .venv/bin/python -m uvicorn app.main:app --reload --port 8001
```

Then open <http://127.0.0.1:8001>.

## MCP server

`mcp_server/server.py` is a read-only MCP server that gives Claude Code access to the expense data. It has two tools:

- `list_expenses(month)`: expenses, newest first.
- `category_totals(month)`: totals in paise for each category.

`month` is optional. When it is given, it must use the format `YYYY-MM`, for example `2026-12`.

It also provides the `monthly-report` skill, which writes a short spending report for one month in rupees.

The server is set up in `.mcp.json`, which runs `.venv/bin/python -m mcp_server.server` and reads `demo.db` through `EXPENSES_DB`. Create the virtual environment first, and seed the demo data if you want results to show. Then approve the `expenses` server when Claude Code asks. If `demo.db` does not exist, the server creates an empty one. To run the server by hand:

```sh
EXPENSES_DB=demo.db .venv/bin/python -m mcp_server.server
```

It speaks MCP over stdio, so it waits for a client and does not print a web address.

## Text to expense

`ai/parse_expense.py` turns one short text, such as "Lunch 250", into one expense. It sends the text to Claude (the `claude` command must be installed and signed in) with the rules in `ai/prompt.md`, then checks the answer with the same `ExpenseIn` model that the API uses. It returns nothing when the text is not exactly one expense.

Run it:

```sh
.venv/bin/python -m ai.parse_expense "Lunch 250"
```

### Evals

`evals/cases.jsonl` holds test texts with the expected result. `evals/run.py` runs each case, grades it with code and prints a score. It uses a fixed date (2026-12-29) so that words like "yesterday" always have the same answer. Pass a number to repeat every case, for example `3`.

```sh
.venv/bin/python -m evals.run
.venv/bin/python -m evals.run 3
```

Each run writes a record to `evals/results/`. That folder is not committed. The tests in `tests/test_ai.py` use a fake instead of Claude, so they never call it.

Scores so far: the first run scored 69% (9 of 13 cases pass), and the latest run also scored 69% (27 of 39 checks, 3 runs per case). Both fail the same four cases: a date without a year, a text with no amount, a text with two expenses and an instruction hidden in the text.

## Contributing and pull requests

The rules for this repository are in `CLAUDE.md`. In short:

- Never commit to `main`. Create a branch for your change.
- Never commit the database files (`*.db`). They are ignored by git.
- Store money as integer paise.
- Every new endpoint needs a test.

### Steps

1. Update `main` and create a branch:

   ```sh
   git switch main
   git pull
   git switch -c feature/short-description
   ```

2. Make your change and run the tests:

   ```sh
   .venv/bin/python -m pytest
   ```

3. Commit your change:

   ```sh
   git add <files>
   git commit -m "Describe the change"
   ```

4. Push the branch. When Claude Code runs `git push`, a hook runs the tests first and blocks the push if any test fails.

   ```sh
   git push -u origin feature/short-description
   ```

5. Open a pull request against `main`:

   ```sh
   gh pr create --base main --title "Describe the change" --body "Summary of the change and how you tested it."
   ```

   You can also open it on GitHub.

6. Check the change before you ask for review. In Claude Code, run `/pr-ready`. It runs the tests, reads the diff against `main` and reports READY or NOT READY.

A person reviews and merges the pull request. Claude Code does not approve or merge pull requests.

## Project layout

```text
app/
  main.py          FastAPI routes
  db.py            All SQLite access
  models.py        Request and response validation
  static/          The web page (index.html)
mcp_server/
  server.py        Read-only MCP server
  skills/          The monthly-report skill
ai/                Text to expense tool and its prompt
evals/             Eval cases and runner
tests/             pytest tests
.claude/           Claude Code settings, hooks, agents and skills
CLAUDE.md          Rules for working on this repository
```
