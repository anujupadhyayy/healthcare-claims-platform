"""Safety checks for the AI assistant. They need no API key and no project data."""
import sys
import tempfile
import unittest
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
import ask  # noqa: E402


class AskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "test.duckdb"
        with duckdb.connect(str(path)) as con:
            con.execute("create schema main_marts")
            con.execute("create table main_marts.dim_patient as select 1 as patient_id")
        self.con = ask.connect(path)
        self.addCleanup(self.con.close)

    def test_select_runs(self):
        self.assertEqual(ask.run_sql(self.con, "select count(*) as n from dim_patient;"), (["n"], [(1,)]))

    def test_changes_and_file_access_are_refused(self):
        for sql in [
            "drop table dim_patient",
            "delete from dim_patient",
            "select 1; drop table dim_patient",
            "copy dim_patient to 'out.csv'",
            "attach 'other.duckdb'",
            "select * from read_csv('/etc/hosts')",
        ]:
            with self.subTest(sql=sql), self.assertRaises((ValueError, duckdb.Error)):
                ask.run_sql(self.con, sql)

    def test_prompt_has_schema_and_question(self):
        prompt = ask.build_prompt("How many patients?", ask.describe_tables(self.con))
        self.assertIn("dim_patient(patient_id INTEGER)", prompt)
        self.assertIn("How many patients?", prompt)

    def test_code_fences_are_removed(self):
        self.assertEqual(ask.clean_sql("```sql\nselect 1\n```"), "select 1")


if __name__ == "__main__":
    unittest.main()
