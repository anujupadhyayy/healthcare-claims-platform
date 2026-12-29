"""Ask a question in plain English: a Gemini model writes the SQL, DuckDB runs it locally.

Only the question and the table and column names are sent to the model, never rows.

    export GEMINI_API_KEY="your-key"
    python ai/ask.py "How many patients were readmitted within 30 days?"
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import duckdb

DATABASE = Path(__file__).resolve().parents[1] / "data" / "claims.duckdb"
DEFAULT_MODEL = "gemini-3.8-flash"
SCHEMA = "main_marts"
MAX_ROWS = 50

# What the column names alone don't tell the model.
NOTES = """- dim_patient: one row per patient. age_band is 'Under 65', '65-74', '75-84' or '85+'. gender is 'Male' or 'Female'.
- fct_visits: one row per visit claim. visit_type is 'Inpatient', 'Outpatient' or 'Physician/other'.
- fct_admissions: one row per hospital stay. For readmission rates, keep only has_full_followup = true
  and average is_readmitted_30d.
- fct_diagnoses joins dim_diagnosis on icd9_code.
- The data is mostly from 2008 to 2010."""


def connect(database=DATABASE):
    """Open the warehouse so that generated SQL cannot change it or touch other files."""
    if not Path(database).exists():
        sys.exit("No database yet. Build the project first (see the README).")
    con = duckdb.connect(str(database), read_only=True)
    con.execute(f"set schema = '{SCHEMA}'")
    con.execute("set enable_external_access = false")
    con.execute("set lock_configuration = true")
    return con


def describe_tables(con):
    rows = con.execute(
        "select table_name, string_agg(column_name || ' ' || data_type, ', ' order by ordinal_position) "
        "from information_schema.columns where table_schema = ? group by table_name order by table_name",
        [SCHEMA],
    ).fetchall()
    return "\n".join(f"{table}({columns})" for table, columns in rows)


def build_prompt(question, tables):
    return (
        "Write one DuckDB SELECT query that answers the question.\n"
        f"Tables:\n{tables}\nNotes:\n{NOTES}\n"
        "Reply with the SQL only, no explanation.\n"
        f"Question: {question}"
    )


def clean_sql(text):
    """Remove the code fences a model may wrap around its answer."""
    lines = [line for line in text.strip().splitlines() if not line.strip().startswith("```")]
    return "\n".join(lines).strip()


def ask_model(prompt):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("Set GEMINI_API_KEY first. A free key comes from Google AI Studio.")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            reply = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"The model request failed: {error.code} {error.reason}")
    return clean_sql(reply["candidates"][0]["content"]["parts"][0]["text"])


def run_sql(con, sql, limit=MAX_ROWS, seconds=30):
    """Run exactly one SELECT statement, with a time limit and a row limit."""
    statements = con.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed.")
    timer = threading.Timer(seconds, con.interrupt)
    timer.start()
    try:
        cursor = con.execute(statements[0])
        return [column[0] for column in cursor.description], cursor.fetchmany(limit)
    finally:
        timer.cancel()


def main():
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('Usage: python ai/ask.py "your question"')
    con = connect()
    sql = ask_model(build_prompt(question, describe_tables(con)))
    print(f"SQL written by the model:\n{sql}\n")
    try:
        columns, rows = run_sql(con, sql)
    except (ValueError, duckdb.Error) as error:
        sys.exit(f"The query was not run: {error}")
    print(" | ".join(columns))
    for row in rows:
        print(" | ".join(str(value) for value in row))


if __name__ == "__main__":
    main()
