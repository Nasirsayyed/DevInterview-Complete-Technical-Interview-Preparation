"""Unit tests for the SQL sandbox runner. Run: python3 -m unittest discover -s backend/tests/sandbox"""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src", "DevInterview.Infrastructure", "CodeExecution"))
import sql_runner  # noqa: E402

SETUP = "CREATE TABLE T (Id INTEGER, Name TEXT, Score REAL);\nINSERT INTO T VALUES (1, 'a', 2.0), (2, 'b', 2.5), (3, NULL, NULL);\n"


def run(query: str):
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            with open("main.sql", "w", encoding="utf-8") as f:
                f.write(query)
            out, err = io.StringIO(), io.StringIO()
            sys.stdin = io.StringIO(SETUP)
            with redirect_stdout(out), redirect_stderr(err):
                code = sql_runner.main()
            return code, out.getvalue(), err.getvalue()
        finally:
            sys.stdin = sys.__stdin__
            os.chdir(cwd)


class SqlRunnerTests(unittest.TestCase):
    def test_formats_rows(self):
        self.assertEqual(run("SELECT Id, Name, Score FROM T ORDER BY Id;"), (0, "1|a|2\n2|b|2.50\n3|NULL|NULL\n", ""))

    def test_leading_comments_are_allowed(self):
        code, out, _ = run("-- Write a single SELECT statement.\n/* block */\nSELECT COUNT(*) FROM T;")
        self.assertEqual((code, out), (0, "3\n"))

    def test_ctes_are_allowed(self):
        self.assertEqual(run("WITH x AS (SELECT Id FROM T) SELECT MAX(Id) FROM x")[:2], (0, "3\n"))

    def test_non_select_is_rejected(self):
        for q in ("DELETE FROM T", "-- sneaky\nDROP TABLE T", "UPDATE T SET Id = 0"):
            code, _, err = run(q)
            self.assertEqual(code, 1, q)
            self.assertIn("Only SELECT", err)

    def test_multiple_statements_are_rejected(self):
        code, _, err = run("SELECT 1; DROP TABLE T;")
        self.assertEqual(code, 1)
        self.assertIn("SQL error", err)

    def test_comment_only_is_empty(self):
        code, _, err = run("-- nothing here\n")
        self.assertEqual(code, 1)
        self.assertIn("Empty query", err)


if __name__ == "__main__":
    unittest.main()
