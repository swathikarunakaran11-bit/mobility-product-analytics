"""Export Power BI star-schema dimension, fact, and aggregate tables from cartpulse.db."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"
PBI_DIR = ROOT_DIR / "dashboard" / "powerbi_data"


def export_powerbi_tables(db_path: Path = DB_PATH, out_dir: Path = PBI_DIR) -> dict[str, int]:
    """Export star-schema CSVs ready for Power BI Desktop import."""
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}

    with sqlite3.connect(db_path) as conn:
        dim_users = pd.read_sql_query(
            """
            SELECT
                u.user_id,
                u.signup_date,
                SUBSTR(u.signup_date, 1, 7) AS cohort_month,
                u.country,
                u.platform,
                u.channel,
                u.age_group,
                u.experiment_group,
                COALESCE(f.features_adopted, 0) AS features_adopted
            FROM users u
            LEFT JOIN (
                SELECT
                    user_id,
                    (
                        MAX(CASE WHEN event_name = 'wishlist_save' THEN 1 ELSE 0 END) +
                        MAX(CASE WHEN event_name = 'price_alert_set' THEN 1 ELSE 0 END) +
                        MAX(CASE WHEN event_name = 'express_pay_enabled' THEN 1 ELSE 0 END)
                    ) AS features_adopted
                FROM events
                GROUP BY user_id
            ) f ON u.user_id = f.user_id
            """,
            conn,
        )

        # Calendar dimension spanning all signup & event dates
        min_date = pd.to_datetime(dim_users["signup_date"]).min()
        max_event = pd.read_sql_query("SELECT MAX(SUBSTR(event_timestamp, 1, 10)) AS d FROM events", conn).iloc[0, 0]
        max_date = pd.to_datetime(max_event)
        dates = pd.date_range(min_date, max_date, freq="D")
        dim_date = pd.DataFrame(
            {
                "date_key": dates.strftime("%Y-%m-%d"),
                "year": dates.year,
                "quarter": "Q" + dates.quarter.astype(str),
                "month_num": dates.month,
                "month_name": dates.strftime("%b"),
                "year_month": dates.strftime("%Y-%m"),
                "day_of_week": dates.strftime("%a"),
            }
        )

        fact_orders = pd.read_sql_query(
            """
            SELECT
                order_id,
                user_id,
                SUBSTR(order_timestamp, 1, 10) AS order_date,
                order_timestamp,
                items_count,
                order_value_usd,
                payment_method
            FROM orders
            """,
            conn,
        )

        fact_events = pd.read_sql_query(
            """
            SELECT
                event_id,
                user_id,
                event_name,
                SUBSTR(event_timestamp, 1, 10) AS event_date,
                days_since_signup,
                session_id
            FROM events
            """,
            conn,
        )

        agg_funnel = pd.read_sql_query(
            """
            WITH stages AS (
                SELECT 'App Visit' AS stage, 1 AS stage_order, COUNT(DISTINCT user_id) AS users_reached
                FROM events WHERE event_name = 'app_visit'
                UNION ALL
                SELECT 'Product View', 2, COUNT(DISTINCT user_id)
                FROM events WHERE event_name = 'product_view'
                UNION ALL
                SELECT 'Add to Cart', 3, COUNT(DISTINCT user_id)
                FROM events WHERE event_name = 'add_to_cart'
                UNION ALL
                SELECT 'Checkout Started', 4, COUNT(DISTINCT user_id)
                FROM events WHERE event_name = 'checkout_started'
                UNION ALL
                SELECT 'Order Completed', 5, COUNT(DISTINCT user_id)
                FROM events WHERE event_name = 'order_completed'
            )
            SELECT stage, stage_order, users_reached FROM stages ORDER BY stage_order
            """,
            conn,
        )

        agg_cohort_retention = pd.read_sql_query(
            """
            WITH cohorts AS (
                SELECT
                    u.user_id,
                    SUBSTR(u.signup_date, 1, 7) AS cohort_month,
                    MAX(CASE WHEN e.days_since_signup = 1 THEN 1 ELSE 0 END) AS d1,
                    MAX(CASE WHEN e.days_since_signup = 3 THEN 1 ELSE 0 END) AS d3,
                    MAX(CASE WHEN e.days_since_signup BETWEEN 7 AND 8 THEN 1 ELSE 0 END) AS d7,
                    MAX(CASE WHEN e.days_since_signup BETWEEN 14 AND 15 THEN 1 ELSE 0 END) AS d14,
                    MAX(CASE WHEN e.days_since_signup BETWEEN 30 AND 31 THEN 1 ELSE 0 END) AS d30
                FROM users u
                LEFT JOIN events e ON u.user_id = e.user_id
                GROUP BY u.user_id, SUBSTR(u.signup_date, 1, 7)
            )
            SELECT
                cohort_month,
                COUNT(*) AS cohort_size,
                ROUND(100.0 * AVG(d1), 2) AS d1_retention_pct,
                ROUND(100.0 * AVG(d3), 2) AS d3_retention_pct,
                ROUND(100.0 * AVG(d7), 2) AS d7_retention_pct,
                ROUND(100.0 * AVG(d14), 2) AS d14_retention_pct,
                ROUND(100.0 * AVG(d30), 2) AS d30_retention_pct
            FROM cohorts
            GROUP BY cohort_month
            ORDER BY cohort_month
            """,
            conn,
        )

    tables = {
        "dim_users": dim_users,
        "dim_date": dim_date,
        "fact_orders": fact_orders,
        "fact_events": fact_events,
        "agg_funnel": agg_funnel,
        "agg_cohort_retention": agg_cohort_retention,
    }
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
        counts[name] = len(df)
    return counts


if __name__ == "__main__":
    exported = export_powerbi_tables()
    for name, n_rows in exported.items():
        print(f"Exported {name}.csv: {n_rows:,} rows")
