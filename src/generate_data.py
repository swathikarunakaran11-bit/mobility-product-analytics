"""Deterministic synthetic data generator for the CartPulse e-commerce case study."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
N_USERS = 6000
START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2025, 12, 31)

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"


def generate_dataset(seed: int = SEED, n_users: int = N_USERS) -> dict[str, pd.DataFrame]:
    """Generate synthetic users, events, orders, and experiments tables."""
    rng = np.random.default_rng(seed)

    total_days = (END_DATE - START_DATE).days + 1
    signup_offsets = rng.integers(0, total_days, size=n_users)
    signup_dates = [START_DATE + timedelta(days=int(d)) for d in signup_offsets]

    countries = rng.choice(["IN", "US", "UK", "DE", "SG"], size=n_users, p=[0.32, 0.28, 0.16, 0.14, 0.10])
    platforms = rng.choice(["Android", "iOS", "Web"], size=n_users, p=[0.44, 0.34, 0.22])
    channels = rng.choice(
        ["Organic", "Paid Search", "Paid Social", "Referral", "Email"],
        size=n_users,
        p=[0.30, 0.25, 0.22, 0.13, 0.10],
    )
    age_groups = rng.choice(["18-24", "25-34", "35-44", "45+"], size=n_users, p=[0.24, 0.42, 0.22, 0.12])
    variants = rng.choice(["control", "treatment"], size=n_users, p=[0.50, 0.50])

    user_ids = np.arange(1, n_users + 1)

    users_df = pd.DataFrame(
        {
            "user_id": user_ids,
            "signup_date": [d.strftime("%Y-%m-%d") for d in signup_dates],
            "country": countries,
            "platform": platforms,
            "channel": channels,
            "age_group": age_groups,
            "experiment_group": variants,
        }
    )

    experiments_df = pd.DataFrame(
        {
            "user_id": user_ids,
            "experiment_name": "one_page_express_checkout",
            "variant": variants,
            "enrolled_at": users_df["signup_date"],
        }
    )

    channel_mult = {
        "Referral": 1.28,
        "Email": 1.15,
        "Organic": 1.05,
        "Paid Search": 0.90,
        "Paid Social": 0.78,
    }
    platform_mult = {"iOS": 1.08, "Android": 1.00, "Web": 0.82}
    country_aov = {"US": 58.0, "UK": 52.0, "DE": 49.0, "SG": 54.0, "IN": 32.0}

    events_rows: list[tuple[int, int, str, str, int, str]] = []
    orders_rows: list[tuple[int, int, str, int, float, str]] = []
    event_id = 1
    order_id = 1

    retention_checkpoints = [1, 3, 7, 14, 21, 30, 45, 60]

    for idx in range(n_users):
        uid = int(user_ids[idx])
        s_date = signup_dates[idx]
        plat = str(platforms[idx])
        chan = str(channels[idx])
        ctry = str(countries[idx])
        var = str(variants[idx])

        c_m = channel_mult[chan]
        p_m = platform_mult[plat]

        # Engagement feature adoption (observational driver of retention)
        adopted_features: list[str] = []
        if rng.random() < min(0.55, 0.34 * c_m):
            adopted_features.append("wishlist_save")
        if rng.random() < min(0.45, 0.24 * c_m):
            adopted_features.append("price_alert_set")
        if rng.random() < (0.36 if var == "treatment" else 0.18):
            adopted_features.append("express_pay_enabled")

        n_features = len(adopted_features)

        def add_session(day_offset: int, session_seq: int, allow_features: bool = False) -> None:
            nonlocal event_id, order_id
            base_sec = int(rng.integers(3600, 79200))
            ts = s_date + timedelta(days=day_offset, seconds=base_sec)
            sess_id = f"S-{uid}-{session_seq}"

            def emit(ev_name: str, delta_sec: int) -> str:
                nonlocal event_id
                ev_ts = (ts + timedelta(seconds=delta_sec)).strftime("%Y-%m-%d %H:%M:%S")
                events_rows.append((event_id, uid, ev_name, ev_ts, day_offset, sess_id))
                event_id += 1
                return ev_ts

            emit("app_visit", 0)

            if allow_features:
                for f_idx, feat in enumerate(adopted_features):
                    emit(feat, 40 + f_idx * 25)

            p_view = min(0.95, 0.80 * p_m)
            if rng.random() >= p_view:
                return
            emit("product_view", 120)

            p_cart = min(0.85, 0.44 * c_m * p_m)
            if rng.random() >= p_cart:
                return
            emit("add_to_cart", 260)

            p_checkout = min(0.90, 0.68 * p_m)
            if rng.random() >= p_checkout:
                return
            emit("checkout_started", 410)

            # Treatment lifts checkout completion significantly
            base_complete = 0.61 if var == "control" else 0.74
            p_complete = min(0.95, base_complete * (1.03 if plat != "Web" else 0.90))
            if rng.random() >= p_complete:
                return
            order_ts = emit("order_completed", 520)

            items = int(rng.integers(1, 5))
            base_aov = country_aov[ctry] * (1.0 + 0.08 * (items - 1)) * (1.06 if chan == "Referral" else 1.0)
            order_val = round(float(max(8.0, rng.normal(base_aov, base_aov * 0.25))), 2)

            if var == "treatment" and rng.random() < 0.45:
                pay_method = "ExpressPay"
            elif ctry == "IN" and rng.random() < 0.48:
                pay_method = "UPI"
            else:
                pay_method = str(rng.choice(["Card", "Wallet"], p=[0.72, 0.28]))

            orders_rows.append((order_id, uid, order_ts, items, order_val, pay_method))
            order_id += 1

        # Day 0 signup session
        add_session(day_offset=0, session_seq=1, allow_features=True)

        # Follow-up sessions across retention windows
        ret_boost = 1.0 + 0.45 * n_features
        session_counter = 2
        for cp in retention_checkpoints:
            # Decay probability over time, modulated by channel and feature adoption
            base_ret = 0.24 * np.exp(-cp / 28.0) + 0.04
            p_ret = min(0.75, base_ret * c_m * ret_boost)
            if rng.random() < p_ret:
                jitter = int(rng.integers(0, 2)) if cp >= 7 else 0
                add_session(day_offset=cp + jitter, session_seq=session_counter, allow_features=False)
                session_counter += 1

    events_df = pd.DataFrame(
        events_rows,
        columns=["event_id", "user_id", "event_name", "event_timestamp", "days_since_signup", "session_id"],
    )
    orders_df = pd.DataFrame(
        orders_rows,
        columns=["order_id", "user_id", "order_timestamp", "items_count", "order_value_usd", "payment_method"],
    )

    return {
        "users": users_df,
        "events": events_df,
        "orders": orders_df,
        "experiments": experiments_df,
    }


def save_dataset(tables: dict[str, pd.DataFrame], output_dir: Path = RAW_DIR) -> None:
    """Persist generated tables to CSV files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(output_dir / f"{name}.csv", index=False)


if __name__ == "__main__":
    generated = generate_dataset()
    save_dataset(generated)
    for table_name, table_df in generated.items():
        print(f"Saved {table_name}.csv: {len(table_df):,} rows")
