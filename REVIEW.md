# Review instructions

## What Important means here

Use Important only for problems that give a user a wrong amount, lose or expose data,
or stop the app from working. Style and naming are Nit at most.

## Always check

- Money stays an integer number of paise. No float in any calculation, import or export.
- Each new or changed endpoint has a test for success, invalid input and a missing record.
- User text is never added to the page with innerHTML.
- User text in a CSV file cannot run as a spreadsheet formula.
- SQL uses parameters, never text joined with user input.
- The MCP server has no tool that changes data.
- Every number from a client has a lower and an upper limit that fits a signed 64-bit integer. A value that is too large returns 422, never 500.
- Each field, such as month, has one shared check that the API and the MCP server both use. Patterns use [0-9], not \d.

## Do not report

- Formatting. Ruff and GitHub Actions check it.
- Missing login or user accounts. This is a personal app that runs on one computer.

## Format

Report at most three Nits. For each finding, give the file, the line and one example
that shows the problem.
