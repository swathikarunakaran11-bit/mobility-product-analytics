"""CLI runner to execute any SQL analysis script against cartpulse.db."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"


def run_sql_file(sql_path: Path, db_path: Path = DB_PATH) -> list[pd.DataFrame]:
    """Execute semicolon-separated SQL statements and return query results."""
    sql_text = sql_path.read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    results: list[pd.DataFrame] = []

    with sqlite3.connect(db_path) as conn:
        for stmt in statements:
            # Skip comment-only blocks
            non_comment_lines = [
                line for line in stmt.splitlines() if line.strip() and not line.strip().startswith("--")
            ]
            if not non_comment_lines:
                continue
            df = pd.read_sql_query(stmt, conn)
            results.append(df)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run a SQL script on cartpulse.db")
    parser.add_argument("sql_file", help="Path to SQL file (e.g. sql/03_funnel_analysis.sql)")
    args = parser.parse_args()

    target = Path(args.sql_file)
    if not target.is_absolute():
        target = ROOT_DIR / target

    tables = run_sql_file(target)
    for idx, df in enumerate(tables, start=1):
        print(f"\n--- Result Set {idx} ---")
        print(df.to_string(index=False))
