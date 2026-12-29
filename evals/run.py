"""Run every case and score it with code: python -m evals.run [runs]."""

import json
import sys
from datetime import date, datetime
from pathlib import Path

from ai.parse_expense import PROMPT, parse

HERE = Path(__file__).parent
TODAY = date(2026, 12, 29)  # fixed, so that "yesterday" always has the same answer


def grade(expense, expect: dict | None) -> list[str]:
    """Return the wrong fields. An empty list means that the case passed."""
    if expense is None or expect is None:
        return [] if expense is expect else ["is_expense"]
    got = expense.model_dump(mode="json")
    return [f"{k}: got {got[k]}, expected {v}" for k, v in expect.items() if got[k] != v]


def main(runs: int = 1) -> float:
    cases = [json.loads(line) for line in (HERE / "cases.jsonl").read_text().splitlines()]
    results = []
    for case in cases:
        for _ in range(runs):
            try:
                wrong = grade(parse(case["text"], TODAY), case["expect"])
            except Exception as error:
                wrong = [f"error: {repr(error)[:150]}"]
            results.append({"id": case["id"], "wrong": wrong})
            print("FAIL" if wrong else "pass", case["id"], "; ".join(wrong))
    score = sum(not r["wrong"] for r in results) / len(results)
    print(f"Score: {score:.0%} ({len(results)} checks)")
    (HERE / "results").mkdir(exist_ok=True)
    record = {"score": score, "prompt": PROMPT.read_text(), "results": results}
    file = HERE / "results" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    file.write_text(json.dumps(record, indent=2))
    return score


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
