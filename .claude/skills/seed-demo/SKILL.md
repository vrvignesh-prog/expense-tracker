---
name: seed-demo
description: Replaces demo.db with new sample expenses for testing.
disable-model-invocation: true
argument-hint: "[number of expenses]"
allowed-tools: Bash(.venv/bin/python .claude/skills/seed-demo/scripts/seed.py *)
---

Number of expenses: $ARGUMENTS
If the number is empty, use 30.

1. From the project folder, run:
   .venv/bin/python .claude/skills/seed-demo/scripts/seed.py NUMBER
2. Report the output in one sentence.
3. Tell the user to view the data with:
   EXPENSES_DB=demo.db .venv/bin/python -m uvicorn app.main:app --reload --port 8001
