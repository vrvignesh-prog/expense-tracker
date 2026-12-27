---
name: monthly-report
description: Writes a short spending report for one month from the expense tracker. Use when the user asks for a monthly summary or report.
---

# Monthly report

1. Find the month in the request, in YYYY-MM format. If there is none, ask for it.
2. Call category_totals and list_expenses for that month.
3. Convert paise to rupees and use Indian number format, for example ₹1,25,000.00.
4. Reply with:
   - the total for the month
   - a table of categories, highest first, with the percentage of the total
   - the three largest expenses
5. If the month has no expenses, say so and stop.

Use only the data from the tools. Do not guess missing values.
