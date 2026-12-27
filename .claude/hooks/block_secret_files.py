"""PreToolUse hook: stop edits to database files and .env files."""

import json
import os
import sys

data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")
name = os.path.basename(path)

if name.endswith(".db") or name.startswith(".env"):
    print(
        f"Edit blocked: {name} is a database or environment file. Claude must not change it.",
        file=sys.stderr,
    )
    sys.exit(2)
