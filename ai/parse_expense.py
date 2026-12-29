"""Turn a short text into an expense with Claude: python -m ai.parse_expense "Lunch 250"."""

import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from app.models import Category, ExpenseIn

PROMPT = Path(__file__).parent / "prompt.md"
SCHEMA = {
    "type": "object",
    "properties": {
        "is_expense": {"type": "boolean"},
        "amount_paise": {"type": ["integer", "null"]},
        "category": {"enum": [c.value for c in Category] + [None]},
        "date": {"type": ["string", "null"]},
        "description": {"type": ["string", "null"]},
    },
    "required": ["is_expense", "amount_paise", "category", "date", "description"],
    "additionalProperties": False,
}


def ask_claude(text: str, today: date) -> dict:
    """One Claude call without tools, project settings or MCP servers."""
    command = ["claude", "-p", "--model", "haiku", "--safe-mode", "--no-session-persistence"]
    command += ["--tools", "", "--output-format", "json", "--json-schema", json.dumps(SCHEMA)]
    command += ["--system-prompt", PROMPT.read_text()]
    message = f"Today is {today:%A, %Y-%m-%d}.\n<text>\n{text}\n</text>"
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(
            command, input=message, capture_output=True, text=True, timeout=120, cwd=folder
        )
    try:
        reply = json.loads(done.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(done.stderr.strip() or done.stdout.strip() or "no answer from Claude")
    if reply.get("is_error") or "structured_output" not in reply:
        raise RuntimeError(reply.get("result") or "no structured output")
    return reply["structured_output"]


def parse(text: str, today: date | None = None) -> ExpenseIn | None:
    """Return a checked expense, or None when the text is not one expense."""
    answer = ask_claude(text[:500], today or date.today())
    if not answer.pop("is_expense"):
        return None
    answer["description"] = answer["description"] or ""
    return ExpenseIn(**answer)


if __name__ == "__main__":
    expense = parse(" ".join(sys.argv[1:]))
    print(expense.model_dump_json(indent=2) if expense else "This is not one expense.")
