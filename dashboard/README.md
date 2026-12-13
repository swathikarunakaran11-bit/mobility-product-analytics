# Power BI Dashboard Package (`CartPulse`)

This folder provides the complete **Power BI data model, DAX measures, Power Query (M) script, and 6-page report blueprint** for the CartPulse Product Analytics Case Study.

> **Note:** Binary `.pbix` files are created by Power BI Desktop's GUI. Run `python src/export_powerbi_tables.py` to generate the star-schema CSVs in `dashboard/powerbi_data/`, load them into Power BI Desktop (free on Windows), paste the DAX measures from [`dax_measures.dax`](dax_measures.dax), and save the workbook as `dashboard/CartPulse_Dashboard.pbix`.

---

## 1. Star Schema & Relationships

Generate the tables first:

```bash
python src/export_powerbi_tables.py
```

Load the exported CSVs from `dashboard/powerbi_data/` (or use [`power_query_setup.m`](power_query_setup.m)) and configure these **One-to-Many (`1:*`)** single-direction relationships:

| From (Dimension) | To (Fact) | Cardinality |
|---|---|---|
| `dim_users[user_id]` | `fact_orders[user_id]` | `1:*` |
| `dim_users[user_id]` | `fact_events[user_id]` | `1:*` |
| `dim_date[date_key]` | `fact_orders[order_date]` | `1:*` |
| `dim_date[date_key]` | `dim_users[signup_date]` | `1:*` (inactive, or use `USERELATIONSHIP`) |

Pre-aggregated helper tables for fast visuals:
- `agg_funnel.csv` (sorted by `stage_order`)
- `agg_cohort_retention.csv` (monthly cohort matrix `D1`–`D30`)

---

## 2. DAX Measures

All 24 KPI, funnel, retention, and experiment measures are defined in [`dax_measures.dax`](dax_measures.dax), including:
- **Core KPIs:** `[Total Users]`, `[Paying Users]`, `[User Conversion %]`, `[Total Revenue USD]`, `[ARPU USD]`, `[ARPPU USD]`, `[AOV USD]`
- **Funnel:** `[Product Viewers]`, `[Cart Adders]`, `[Checkout Starters]`, `[View to Cart %]`, `[Checkout Completion %]`, `[Checkout Abandonment %]`
- **Retention:** `[Day 1 Retention %]`, `[Day 7 Retention %]`, `[Day 30 Retention %]`
- **A/B Test:** `[Control Conversion %]`, `[Treatment Conversion %]`, `[Experiment Uplift pp]`, `[Control ARPU USD]`, `[Treatment ARPU USD]`, `[ARPU Uplift %]`

---

## 3. Recommended 6-Page Report Layout

1. **Executive Overview:** KPI cards (`Total Users`, `User Conversion %`, `Total Revenue USD`, `ARPU USD`, `Day 30 Retention %`), monthly revenue trend (`dim_date[year_month]`), and slicers (`country`, `platform`, `channel`).
2. **Acquisition & Platform Performance:** Clustered bar charts for `[User Conversion %]` and `[ARPU USD]` by `dim_users[channel]` and `dim_users[platform]`.
3. **Product Funnel:** Funnel chart using `agg_funnel[stage]` (sorted by `stage_order`) and `[View to Cart %]` / `[Checkout Abandonment %]` cards by platform.
4. **Cohort & Retention Analysis:** Matrix visual from `agg_cohort_retention` with conditional background formatting on `d1_retention_pct` through `d30_retention_pct`, plus D30 retention by `dim_users[features_adopted]`.
5. **A/B Experiment (`one_page_express_checkout`):** Side-by-side KPI cards for `[Control Conversion %]` vs `[Treatment Conversion %]`, `[Experiment Uplift pp]`, and `[ARPU Uplift %]` broken down by `platform` and `payment_method`.
6. **Executive Recommendations:** Narrative text boxes summarizing the checkout rollout, Web UX fix, and channel budget reallocation.
