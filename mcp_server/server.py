"""Read-only MCP server for the expense tracker."""

import re
from pathlib import Path

from mcp.extensions.skills.server import Skills
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from app import db

server = MCPServer(
    "expenses",
    instructions="Read-only access to the expense tracker. Amounts are integer paise.",
    extensions=[Skills(Path(__file__).parent / "skills")],
)


def check_month(month: str | None) -> None:
    if month is not None and not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise ToolError("month must use the format YYYY-MM, for example 2026-12")


@server.tool()
def list_expenses(month: str | None = None) -> list[dict]:
    """List expenses, newest first. Optional month in YYYY-MM format."""
    check_month(month)
    return db.list_expenses(month)


@server.tool()
def category_totals(month: str | None = None) -> list[dict]:
    """Total in paise for each category. Optional month in YYYY-MM format."""
    check_month(month)
    return db.category_totals(month)


if __name__ == "__main__":
    db.init_schema()
    server.run()
