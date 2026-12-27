"""Fill demo.db with sample expenses for the current and previous month."""

import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.getcwd())
os.environ["EXPENSES_DB"] = "demo.db"

from app import db  # noqa: E402

SAMPLES = {
    "Food": ["Lunch", "Groceries", "Coffee"],
    "Travel": ["Metro card", "Taxi", "Fuel"],
    "Bills": ["Electricity", "Internet", "Mobile"],
    "Shopping": ["Shoes", "Books", "Headphones"],
    "Other": ["Gift", "Haircut", "Medicine"],
}

count = int(sys.argv[1]) if len(sys.argv) > 1 else 30
if os.path.exists("demo.db"):
    os.remove("demo.db")
db.init_schema()

for _ in range(count):
    category = random.choice(list(SAMPLES))
    day = date.today() - timedelta(days=random.randint(0, 45))
    amount_paise = random.randint(50, 5000) * 100
    db.insert_expense(amount_paise, category, day.isoformat(), random.choice(SAMPLES[category]))

print(f"Added {count} sample expenses to demo.db")
