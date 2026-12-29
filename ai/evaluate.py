"""Score the assistant: does its query return the same values as a checked reference query?

    python ai/evaluate.py                    # asks the model (needs GEMINI_API_KEY)
    python ai/evaluate.py --check-reference  # only checks that the reference queries run
"""
import json
import sys
import time
from pathlib import Path

import duckdb

import ask

QUESTIONS = Path(__file__).parent / "questions.json"


def same_result(expected, actual):
    """Ignore column names, column order and row order; compare numbers to 2 decimals."""
    def normalise(rows):
        def value(x):
            return f"{x:.2f}" if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)
        return sorted(sorted(value(x) for x in row) for row in rows)
    return normalise(expected) == normalise(actual)


def main():
    cases = json.loads(QUESTIONS.read_text())
    con = ask.connect()
    if "--check-reference" in sys.argv:
        for case in cases:
            print(ask.run_sql(con, case["sql"])[1][:4], case["question"])
        return
    tables, correct = ask.describe_tables(con), 0
    for case in cases:
        expected = ask.run_sql(con, case["sql"])[1]
        sql = ask.ask_model(ask.build_prompt(case["question"], tables))
        try:
            passed = same_result(expected, ask.run_sql(con, sql)[1])
        except (ValueError, duckdb.Error):
            passed = False
        correct += passed
        print("PASS" if passed else "FAIL", case["question"])
        if not passed:
            print("     ", " ".join(sql.split()))
        time.sleep(5)  # stay within free-tier rate limits
    print(f"\n{correct} of {len(cases)} correct")


if __name__ == "__main__":
    main()
