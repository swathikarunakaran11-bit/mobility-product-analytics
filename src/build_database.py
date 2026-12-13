"""Build the SQLite analytical database from raw CSV files and SQL schema."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"
SCHEMA_PATH = ROOT_DIR / "sql" / "00_schema.sql"


def build_database(
    raw_dir: Path = RAW_DIR,
    db_path: Path = DB_PATH,
    schema_path: Path = SCHEMA_PATH,
) -> Path:
    """Create a fresh SQLite database and load all CSV tables."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        schema_sql = schema_path.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        for table in ["users", "experiments", "events", "orders"]:
            csv_file = raw_dir / f"{table}.csv"
            df = pd.read_csv(csv_file)
            df.to_sql(table, conn, if_exists="append", index=False)

    return db_path


if __name__ == "__main__":
    out = build_database()
    print(f"Built SQLite database at {out}")
