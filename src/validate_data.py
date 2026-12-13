"""Automated data quality validation checks for CartPulse datasets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from scipy.stats import chisquare

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"


@dataclass
class ValidationResult:
    name: str
    passed: bool
    detail: str


def run_validations(raw_dir: Path = RAW_DIR) -> list[ValidationResult]:
    """Run schema, referential integrity, domain, and SRM checks."""
    users = pd.read_csv(raw_dir / "users.csv")
    events = pd.read_csv(raw_dir / "events.csv")
    orders = pd.read_csv(raw_dir / "orders.csv")
    experiments = pd.read_csv(raw_dir / "experiments.csv")

    results: list[ValidationResult] = []

    def check(name: str, cond: bool, detail: str) -> None:
        results.append(ValidationResult(name=name, passed=bool(cond), detail=detail))

    # 1. Row counts and non-empty tables
    check("non_empty_tables", min(len(users), len(events), len(orders), len(experiments)) > 0,
          f"users={len(users)}, events={len(events)}, orders={len(orders)}, experiments={len(experiments)}")

    # 2. Primary key uniqueness
    check("unique_user_ids", users["user_id"].is_unique, f"unique={users['user_id'].nunique()} / {len(users)}")
    check("unique_event_ids", events["event_id"].is_unique, f"unique={events['event_id'].nunique()} / {len(events)}")
    check("unique_order_ids", orders["order_id"].is_unique, f"unique={orders['order_id'].nunique()} / {len(orders)}")
    check("unique_experiment_users", experiments["user_id"].is_unique, f"unique={experiments['user_id'].nunique()}")

    # 3. Null checks
    check("no_nulls_users", int(users.isna().sum().sum()) == 0, f"nulls={int(users.isna().sum().sum())}")
    check("no_nulls_events", int(events.isna().sum().sum()) == 0, f"nulls={int(events.isna().sum().sum())}")
    check("no_nulls_orders", int(orders.isna().sum().sum()) == 0, f"nulls={int(orders.isna().sum().sum())}")
    check("no_nulls_experiments", int(experiments.isna().sum().sum()) == 0, f"nulls={int(experiments.isna().sum().sum())}")

    # 4. Referential integrity
    user_set = set(users["user_id"])
    check("events_fk_users", set(events["user_id"]).issubset(user_set), "All event user_ids exist in users")
    check("orders_fk_users", set(orders["user_id"]).issubset(user_set), "All order user_ids exist in users")
    check("experiments_match_users", set(experiments["user_id"]) == user_set, "1:1 match between users and experiments")

    # 5. Domain & value bounds
    check("non_negative_days_since_signup", bool((events["days_since_signup"] >= 0).all()),
          f"min_day={int(events['days_since_signup'].min())}")
    check("positive_order_values", bool((orders["order_value_usd"] > 0).all()),
          f"min_value={float(orders['order_value_usd'].min()):.2f}")
    check("valid_items_count", bool((orders["items_count"] >= 1).all()),
          f"min_items={int(orders['items_count'].min())}")
    check("valid_platforms", set(users["platform"]).issubset({"iOS", "Android", "Web"}),
          f"platforms={sorted(users['platform'].unique().tolist())}")
    check("valid_variants", set(experiments["variant"]) == {"control", "treatment"},
          f"variants={sorted(experiments['variant'].unique().tolist())}")

    # 6. Cross-table consistency: order_completed events match orders count
    completed_events = events[events["event_name"] == "order_completed"]
    check("order_event_parity", len(completed_events) == len(orders),
          f"order_completed_events={len(completed_events)}, orders={len(orders)}")

    # 7. Experiment assignment consistency & Sample Ratio Mismatch (SRM) check
    merged = users[["user_id", "experiment_group"]].merge(experiments[["user_id", "variant"]], on="user_id")
    check("variant_consistency", bool((merged["experiment_group"] == merged["variant"]).all()),
          "users.experiment_group matches experiments.variant")

    counts = experiments["variant"].value_counts().sort_index()
    _, srm_p = chisquare(counts.values)
    check("experiment_no_srm", bool(srm_p >= 0.01),
          f"control={int(counts['control'])}, treatment={int(counts['treatment'])}, chi2_p={srm_p:.4f}")

    return results


if __name__ == "__main__":
    checks = run_validations()
    failed = [c for c in checks if not c.passed]
    for c in checks:
        status = "PASS" if c.passed else "FAIL"
        print(f"[{status}] {c.name}: {c.detail}")
    print(f"\nSummary: {len(checks) - len(failed)}/{len(checks)} checks passed.")
    if failed:
        raise SystemExit(1)
