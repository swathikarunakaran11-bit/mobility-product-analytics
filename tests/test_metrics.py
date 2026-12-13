"""Pytest suite verifying analytical SQL scripts, monotonic funnel, and A/B test stats."""

from pathlib import Path
import sqlite3

import pandas as pd

from src.analyze_and_plot import compute_ab_test
from src.export_powerbi_tables import export_powerbi_tables
from src.run_sql import run_sql_file

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"


def test_funnel_is_strictly_non_increasing() -> None:
    df = run_sql_file(ROOT_DIR / "sql" / "03_funnel_analysis.sql", DB_PATH)[0]
    counts = df["users_reached"].tolist()
    assert len(counts) == 5
    assert counts[0] == 6000
    assert all(counts[i] >= counts[i + 1] for i in range(len(counts) - 1))


def test_ab_test_significance_and_positive_lift() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        res = compute_ab_test(conn)
    assert res["n_control"] + res["n_treatment"] == 6000
    assert res["diff_pp"] > 0
    assert res["z_p_value"] < 0.05
    assert res["arpu_diff_usd"] > 0
    assert res["welch_p_value"] < 0.05


def test_all_sql_scripts_execute_cleanly() -> None:
    sql_files = sorted((ROOT_DIR / "sql").glob("*.sql"))
    for sql_file in sql_files:
        if sql_file.name == "00_schema.sql":
            continue
        results = run_sql_file(sql_file, DB_PATH)
        assert len(results) >= 1, f"{sql_file.name} produced no result sets"
        for df in results:
            assert not df.empty, f"{sql_file.name} returned an empty DataFrame"


def test_powerbi_star_schema_exports_match_db() -> None:
    counts = export_powerbi_tables(DB_PATH)
    assert counts["dim_users"] == 6000
    assert counts["agg_funnel"] == 5
    assert counts["agg_cohort_retention"] == 12
    pbi_dir = ROOT_DIR / "dashboard" / "powerbi_data"
    orders_csv = pd.read_csv(pbi_dir / "fact_orders.csv")
    with sqlite3.connect(DB_PATH) as conn:
        db_rev = conn.execute("SELECT ROUND(SUM(order_value_usd), 2) FROM orders").fetchone()[0]
    assert round(float(orders_csv["order_value_usd"].sum()), 2) == db_rev
