"""Pytest suite validating raw CSV quality and SQL audit checks."""

from pathlib import Path
import sqlite3

from src.run_sql import run_sql_file
from src.validate_data import run_validations

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"
DATA_QUALITY_SQL = ROOT_DIR / "sql" / "01_data_quality.sql"


def test_all_python_data_quality_checks_pass() -> None:
    results = run_validations()
    failures = [f"{r.name}: {r.detail}" for r in results if not r.passed]
    assert not failures, "Data quality checks failed:\n" + "\n".join(failures)


def test_sql_data_quality_audit_zero_issues() -> None:
    assert DB_PATH.exists(), "SQLite database must exist before running SQL audit tests"
    tables = run_sql_file(DATA_QUALITY_SQL, DB_PATH)
    assert len(tables) == 1
    df = tables[0]
    failing_rows = df[df["issue_count"] != 0]
    assert failing_rows.empty, f"SQL audit found issues:\n{failing_rows}"


def test_sqlite_table_counts_match_csv() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        users_n = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        exp_n = conn.execute("SELECT COUNT(*) FROM experiments").fetchone()[0]
        orders_n = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        completed_ev_n = conn.execute(
            "SELECT COUNT(*) FROM events WHERE event_name = 'order_completed'"
        ).fetchone()[0]

    assert users_n == 6000
    assert exp_n == 6000
    assert orders_n == completed_ev_n
