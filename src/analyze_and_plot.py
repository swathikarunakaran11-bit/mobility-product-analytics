"""Statistical analysis, A/B hypothesis testing, chart export, and insight generation."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "cartpulse.db"
IMAGES_DIR = ROOT_DIR / "images"
INSIGHTS_DIR = ROOT_DIR / "insights"

sns.set_theme(style="whitegrid", context="notebook")


def compute_ab_test(conn: sqlite3.Connection) -> dict[str, float | int]:
    """Run two-proportion z-test (conversion) and Welch t-test (ARPU)."""
    df = pd.read_sql_query(
        """
        SELECT
            ex.variant,
            u.user_id,
            CASE WHEN COUNT(o.order_id) > 0 THEN 1 ELSE 0 END AS converted,
            COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
        FROM experiments ex
        JOIN users u ON ex.user_id = u.user_id
        LEFT JOIN orders o ON u.user_id = o.user_id
        GROUP BY ex.variant, u.user_id
        """,
        conn,
    )
    ctrl = df[df["variant"] == "control"]
    trt = df[df["variant"] == "treatment"]

    n_c, n_t = len(ctrl), len(trt)
    conv_c, conv_t = int(ctrl["converted"].sum()), int(trt["converted"].sum())
    p_c, p_t = conv_c / n_c, conv_t / n_t
    diff_pp = (p_t - p_c) * 100.0
    rel_lift_pct = ((p_t - p_c) / p_c) * 100.0

    # Two-proportion z-test (pooled SE) & 95% unpooled CI
    p_pool = (conv_c + conv_t) / (n_c + n_t)
    se_pool = np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t))
    z_stat = (p_t - p_c) / se_pool
    z_p = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    se_unpooled = np.sqrt((p_c * (1.0 - p_c) / n_c) + (p_t * (1.0 - p_t) / n_t))
    ci_low_pp = (p_t - p_c - 1.96 * se_unpooled) * 100.0
    ci_high_pp = (p_t - p_c + 1.96 * se_unpooled) * 100.0

    # Welch t-test for ARPU
    arpu_c = float(ctrl["revenue_usd"].mean())
    arpu_t = float(trt["revenue_usd"].mean())
    t_stat, t_p = stats.ttest_ind(trt["revenue_usd"], ctrl["revenue_usd"], equal_var=False)

    return {
        "n_control": n_c,
        "n_treatment": n_t,
        "conv_control": conv_c,
        "conv_treatment": conv_t,
        "rate_control_pct": round(p_c * 100.0, 2),
        "rate_treatment_pct": round(p_t * 100.0, 2),
        "diff_pp": round(diff_pp, 2),
        "rel_lift_pct": round(rel_lift_pct, 2),
        "ci_low_pp": round(ci_low_pp, 2),
        "ci_high_pp": round(ci_high_pp, 2),
        "z_stat": round(float(z_stat), 3),
        "z_p_value": float(z_p),
        "arpu_control_usd": round(arpu_c, 2),
        "arpu_treatment_usd": round(arpu_t, 2),
        "arpu_diff_usd": round(arpu_t - arpu_c, 2),
        "welch_t_stat": round(float(t_stat), 3),
        "welch_p_value": float(t_p),
    }


def export_charts(conn: sqlite3.Connection, ab_stats: dict[str, float | int]) -> dict[str, object]:
    """Compute core tables and render 4 charts into images/."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Conversion Funnel
    funnel_df = pd.read_sql_query(
        """
        WITH stages AS (
            SELECT 'App Visit' AS stage, 1 AS ord, COUNT(DISTINCT user_id) AS users FROM events WHERE event_name='app_visit'
            UNION ALL
            SELECT 'Product View', 2, COUNT(DISTINCT user_id) FROM events WHERE event_name='product_view'
            UNION ALL
            SELECT 'Add to Cart', 3, COUNT(DISTINCT user_id) FROM events WHERE event_name='add_to_cart'
            UNION ALL
            SELECT 'Checkout Started', 4, COUNT(DISTINCT user_id) FROM events WHERE event_name='checkout_started'
            UNION ALL
            SELECT 'Order Completed', 5, COUNT(DISTINCT user_id) FROM events WHERE event_name='order_completed'
        )
        SELECT stage, users FROM stages ORDER BY ord
        """,
        conn,
    )
    top_u = funnel_df["users"].iloc[0]
    funnel_df["pct"] = 100.0 * funnel_df["users"] / top_u

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    colors = sns.color_palette("Blues_r", len(funnel_df))
    bars = ax.barh(funnel_df["stage"][::-1], funnel_df["pct"][::-1], color=colors[::-1])
    ax.set_xlim(0, 115)
    ax.set_xlabel("% of Signed-Up Users")
    ax.set_title("CartPulse Shopping & Checkout Funnel", fontweight="bold")
    for bar, (_, row) in zip(bars, funnel_df[::-1].iterrows()):
        ax.text(
            bar.get_width() + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{row['pct']:.1f}% ({int(row['users']):,})",
            va="center",
            fontsize=9.5,
        )
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "01_conversion_funnel.png", dpi=160)
    plt.close(fig)

    # 2. Cohort Retention Heatmap
    cohort_df = pd.read_sql_query(
        """
        WITH cohorts AS (
            SELECT
                u.user_id,
                SUBSTR(u.signup_date, 1, 7) AS cohort_month,
                MAX(CASE WHEN e.days_since_signup = 1 THEN 1 ELSE 0 END) AS D1,
                MAX(CASE WHEN e.days_since_signup = 3 THEN 1 ELSE 0 END) AS D3,
                MAX(CASE WHEN e.days_since_signup BETWEEN 7 AND 8 THEN 1 ELSE 0 END) AS D7,
                MAX(CASE WHEN e.days_since_signup BETWEEN 14 AND 15 THEN 1 ELSE 0 END) AS D14,
                MAX(CASE WHEN e.days_since_signup BETWEEN 30 AND 31 THEN 1 ELSE 0 END) AS D30
            FROM users u
            LEFT JOIN events e ON u.user_id = e.user_id
            GROUP BY u.user_id, SUBSTR(u.signup_date, 1, 7)
        )
        SELECT
            cohort_month,
            ROUND(100.0 * AVG(D1), 1) AS D1,
            ROUND(100.0 * AVG(D3), 1) AS D3,
            ROUND(100.0 * AVG(D7), 1) AS D7,
            ROUND(100.0 * AVG(D14), 1) AS D14,
            ROUND(100.0 * AVG(D30), 1) AS D30
        FROM cohorts
        GROUP BY cohort_month
        ORDER BY cohort_month
        """,
        conn,
    ).set_index("cohort_month")

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    sns.heatmap(cohort_df, annot=True, fmt=".1f", cmap="YlGnBu", cbar_kws={"label": "Retention (%)"}, ax=ax)
    ax.set_title("Monthly Signup Cohort Retention (%)", fontweight="bold")
    ax.set_ylabel("Signup Cohort")
    ax.set_xlabel("Days Since Signup")
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "02_cohort_retention_heatmap.png", dpi=160)
    plt.close(fig)

    # 3. Channel Performance (Conversion & ARPU)
    chan_df = pd.read_sql_query(
        """
        WITH user_rev AS (
            SELECT
                u.user_id,
                u.channel,
                COUNT(o.order_id) AS orders_count,
                COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
            FROM users u
            LEFT JOIN orders o ON u.user_id = o.user_id
            GROUP BY u.user_id, u.channel
        )
        SELECT
            channel,
            ROUND(100.0 * SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS conversion_pct,
            ROUND(SUM(revenue_usd) / COUNT(*), 2) AS arpu_usd
        FROM user_rev
        GROUP BY channel
        ORDER BY arpu_usd DESC
        """,
        conn,
    )

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    sns.barplot(data=chan_df, x="conversion_pct", y="channel", hue="channel", palette="viridis", legend=False, ax=axes[0])
    axes[0].set_title("Conversion Rate by Channel (%)", fontweight="bold")
    axes[0].set_xlabel("Conversion (%)")
    axes[0].set_ylabel("")
    for idx, val in enumerate(chan_df["conversion_pct"]):
        axes[0].text(val + 0.5, idx, f"{val:.1f}%", va="center", fontsize=9)
    axes[0].set_xlim(0, chan_df["conversion_pct"].max() * 1.22)

    sns.barplot(data=chan_df, x="arpu_usd", y="channel", hue="channel", palette="magma", legend=False, ax=axes[1])
    axes[1].set_title("ARPU by Acquisition Channel (USD)", fontweight="bold")
    axes[1].set_xlabel("ARPU ($)")
    axes[1].set_ylabel("")
    for idx, val in enumerate(chan_df["arpu_usd"]):
        axes[1].text(val + 0.3, idx, f"${val:.2f}", va="center", fontsize=9)
    axes[1].set_xlim(0, chan_df["arpu_usd"].max() * 1.22)

    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "03_channel_performance.png", dpi=160)
    plt.close(fig)

    # 4. A/B Test Results
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.4))
    variants = ["Control\n(Multi-Step)", "Treatment\n(One-Page Express)"]
    rates = [ab_stats["rate_control_pct"], ab_stats["rate_treatment_pct"]]
    ci_half = (ab_stats["ci_high_pp"] - ab_stats["ci_low_pp"]) / 2.0

    axes[0].bar(variants, rates, color=["#6c757d", "#1f77b4"], width=0.52)
    axes[0].set_ylim(0, max(rates) * 1.28)
    axes[0].set_ylabel("Conversion Rate (%)")
    axes[0].set_title(f"Conversion Lift: +{ab_stats['diff_pp']:.2f} pp (p={ab_stats['z_p_value']:.4f})", fontweight="bold")
    for i, r in enumerate(rates):
        axes[0].text(i, r + 0.6, f"{r:.2f}%", ha="center", fontweight="bold")

    arpus = [ab_stats["arpu_control_usd"], ab_stats["arpu_treatment_usd"]]
    axes[1].bar(variants, arpus, color=["#6c757d", "#2ca02c"], width=0.52)
    axes[1].set_ylim(0, max(arpus) * 1.28)
    axes[1].set_ylabel("ARPU (USD)")
    axes[1].set_title(
        f"ARPU Lift: +${ab_stats['arpu_diff_usd']:.2f} (p={ab_stats['welch_p_value']:.4f})",
        fontweight="bold",
    )
    for i, a in enumerate(arpus):
        axes[1].text(i, a + 0.3, f"${a:.2f}", ha="center", fontweight="bold")

    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "04_ab_test_results.png", dpi=160)
    plt.close(fig)

    # Feature adoption vs D30 retention
    feature_df = pd.read_sql_query(
        """
        WITH user_features AS (
            SELECT
                u.user_id,
                (
                    MAX(CASE WHEN e.event_name = 'wishlist_save' THEN 1 ELSE 0 END) +
                    MAX(CASE WHEN e.event_name = 'price_alert_set' THEN 1 ELSE 0 END) +
                    MAX(CASE WHEN e.event_name = 'express_pay_enabled' THEN 1 ELSE 0 END)
                ) AS features_adopted,
                MAX(CASE WHEN e.days_since_signup BETWEEN 30 AND 31 THEN 1 ELSE 0 END) AS retained_d30
            FROM users u
            LEFT JOIN events e ON u.user_id = e.user_id
            GROUP BY u.user_id
        )
        SELECT
            features_adopted,
            COUNT(*) AS users,
            ROUND(100.0 * AVG(retained_d30), 2) AS d30_retention_pct
        FROM user_features
        GROUP BY features_adopted
        ORDER BY features_adopted
        """,
        conn,
    )

    kpi_df = pd.read_sql_query(
        """
        WITH user_orders AS (
            SELECT
                u.user_id,
                COUNT(o.order_id) AS order_count,
                COALESCE(SUM(o.order_value_usd), 0.0) AS total_revenue
            FROM users u
            LEFT JOIN orders o ON u.user_id = o.user_id
            GROUP BY u.user_id
        )
        SELECT
            COUNT(*) AS total_users,
            SUM(CASE WHEN order_count > 0 THEN 1 ELSE 0 END) AS paying_users,
            SUM(order_count) AS total_orders,
            ROUND(SUM(total_revenue), 2) AS total_revenue_usd,
            ROUND(100.0 * SUM(CASE WHEN order_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS user_conversion_pct,
            ROUND(SUM(total_revenue) / COUNT(*), 2) AS arpu_usd,
            ROUND(SUM(total_revenue) / SUM(order_count), 2) AS aov_usd
        FROM user_orders
        """,
        conn,
    )

    plat_df = pd.read_sql_query(
        """
        WITH user_rev AS (
            SELECT
                u.user_id,
                u.platform,
                COUNT(o.order_id) AS orders_count,
                COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
            FROM users u
            LEFT JOIN orders o ON u.user_id = o.user_id
            GROUP BY u.user_id, u.platform
        )
        SELECT
            platform,
            COUNT(*) AS users,
            ROUND(100.0 * SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS conversion_pct,
            ROUND(SUM(revenue_usd) / COUNT(*), 2) AS arpu_usd
        FROM user_rev
        GROUP BY platform
        ORDER BY conversion_pct DESC
        """,
        conn,
    )

    ret_overall = pd.read_sql_query(
        """
        SELECT
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN days_since_signup = 1 THEN user_id END) /
                  (SELECT COUNT(*) FROM users), 2) AS d1_pct,
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN days_since_signup BETWEEN 7 AND 8 THEN user_id END) /
                  (SELECT COUNT(*) FROM users), 2) AS d7_pct,
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN days_since_signup BETWEEN 30 AND 31 THEN user_id END) /
                  (SELECT COUNT(*) FROM users), 2) AS d30_pct
        FROM events
        """,
        conn,
    )

    return {
        "kpi": kpi_df.iloc[0].to_dict(),
        "funnel": funnel_df.to_dict(orient="records"),
        "channels": chan_df.to_dict(orient="records"),
        "platforms": plat_df.to_dict(orient="records"),
        "retention": ret_overall.iloc[0].to_dict(),
        "features": feature_df.to_dict(orient="records"),
        "ab_test": ab_stats,
    }


def write_executive_summary(summary: dict[str, object]) -> Path:
    """Write insights/executive_summary.md populated directly from computed metrics."""
    INSIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    kpi = summary["kpi"]
    ret = summary["retention"]
    ab = summary["ab_test"]
    funnel = summary["funnel"]
    chans = summary["channels"]
    plats = summary["platforms"]
    feats = summary["features"]

    # Identify biggest funnel step drop
    drops = []
    for i in range(1, len(funnel)):
        prev_u = funnel[i - 1]["users"]
        curr_u = funnel[i]["users"]
        drop_pct = 100.0 * (prev_u - curr_u) / prev_u
        drops.append((funnel[i - 1]["stage"], funnel[i]["stage"], round(drop_pct, 1)))
    biggest_drop = max(drops, key=lambda x: x[2])

    md = f"""# Executive Summary: CartPulse Product Analytics Case Study

## 1. Headline Metrics
- **Registered Users:** {int(kpi['total_users']):,}
- **Total Orders:** {int(kpi['total_orders']):,} ({int(kpi['paying_users']):,} paying users)
- **Total Simulated Revenue:** ${kpi['total_revenue_usd']:,.2f}
- **User Conversion Rate:** {kpi['user_conversion_pct']:.2f}%
- **ARPU / AOV:** ${kpi['arpu_usd']:.2f} / ${kpi['aov_usd']:.2f}
- **Retention (D1 / D7 / D30):** {ret['d1_pct']:.2f}% / {ret['d7_pct']:.2f}% / {ret['d30_pct']:.2f}%

## 2. Funnel Bottleneck
The steepest relative drop-off occurs between **{biggest_drop[0]}** and **{biggest_drop[1]}** (**{biggest_drop[2]}%** drop). Improving product discovery, sizing/pricing clarity, and cart incentives at that transition offers the largest top-of-funnel leverage.

## 3. Channel & Platform Quality
- **Top Channel:** `{chans[0]['channel']}` leads with **${chans[0]['arpu_usd']:.2f} ARPU** ({chans[0]['conversion_pct']:.2f}% conversion), whereas `{chans[-1]['channel']}` trails at **${chans[-1]['arpu_usd']:.2f} ARPU** ({chans[-1]['conversion_pct']:.2f}% conversion).
- **Platform Gap:** `{plats[0]['platform']}` converts at **{plats[0]['conversion_pct']:.2f}%** (${plats[0]['arpu_usd']:.2f} ARPU), outperforming `{plats[-1]['platform']}` at **{plats[-1]['conversion_pct']:.2f}%** (${plats[-1]['arpu_usd']:.2f} ARPU).

## 4. Feature Adoption & Retention (Observational)
Day 30 retention scales with engagement feature adoption (`wishlist_save`, `price_alert_set`, `express_pay_enabled`):
"""
    for f in feats:
        md += f"- **{int(f['features_adopted'])} feature(s) adopted** ({int(f['users']):,} users): **{f['d30_retention_pct']:.2f}%** D30 retention\n"

    md += f"""
## 5. A/B Test: One-Page Express Checkout
- **Control ({ab['n_control']:,} users):** {ab['rate_control_pct']:.2f}% conversion, ${ab['arpu_control_usd']:.2f} ARPU
- **Treatment ({ab['n_treatment']:,} users):** {ab['rate_treatment_pct']:.2f}% conversion, ${ab['arpu_treatment_usd']:.2f} ARPU
- **Conversion Uplift:** **+{ab['diff_pp']:.2f} pp** (+{ab['rel_lift_pct']:.2f}% relative; 95% CI [{ab['ci_low_pp']:.2f}, {ab['ci_high_pp']:.2f}] pp; z = {ab['z_stat']:.3f}, p = {ab['z_p_value']:.4g})
- **ARPU Uplift:** **+${ab['arpu_diff_usd']:.2f}** per user (Welch t = {ab['welch_t_stat']:.3f}, p = {ab['welch_p_value']:.4g})

## 6. Recommendations
1. **Roll out One-Page Express Checkout** to 100% of traffic, prioritizing Web where checkout friction is highest.
2. **Focus merchandising & UX testing** on the `{biggest_drop[0]} -> {biggest_drop[1]}` step to lift cart initiation.
3. **Reallocate acquisition spend** toward `{chans[0]['channel']}` and `{chans[1]['channel']}` while tightening `{chans[-1]['channel']}` targeting.
4. **Test proactive prompts** for wishlist and price-alert adoption via a controlled experiment before attributing causality.
"""
    out_path = INSIGHTS_DIR / "executive_summary.md"
    out_path.write_text(md, encoding="utf-8")
    return out_path


def main() -> dict[str, object]:
    with sqlite3.connect(DB_PATH) as conn:
        ab_stats = compute_ab_test(conn)
        summary = export_charts(conn, ab_stats)
    write_executive_summary(summary)
    return summary


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, indent=2))
