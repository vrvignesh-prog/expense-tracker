---
name: pr-ready
description: Checks whether the current branch is ready for a pull request. Use when the user asks if work is ready, or before opening a pull request.
argument-hint: "[area to check closely]"
allowed-tools: Bash(.venv/bin/python -m pytest *) Bash(git diff *) Bash(git status *)
---

## Current state

!`git status --short`

!`git diff main --stat`

## Instructions

1. Run all the tests.
2. Read the full diff against main and check it against the rules in CLAUDE.md.
3. Check this area closely, if one is given: $ARGUMENTS
4. Reply with READY or NOT READY on the first line.
5. Then list each problem with its file and line. If there are none, write a short pull request description.

Do not change any files.
