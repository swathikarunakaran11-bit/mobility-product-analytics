# CartPulse Product Analytics Case Study: Funnel, Retention, Cohorts & A/B Testing

**SQL · Python · SQLite · Statistical Testing · pytest** | **Swathi**

An original end-to-end product analytics case study for **CartPulse**, a simulated multi-platform e-commerce application. The project starts from business questions, generates a reproducible synthetic dataset, validates data integrity with automated SQL and `pytest` checks, analyzes funnel drop-offs, cohort retention, and channel/platform unit economics, evaluates an A/B checkout experiment using frequentist hypothesis testing, and outputs executive recommendations.

> **Synthetic data notice:** All datasets in `data/raw/` are synthetically generated with a fixed seed (`2026`) in `src/generate_data.py`. No real user or personal data is included.

---

## Project Highlights

| Component | Details | Location |
|---|---|---|
| **Synthetic Data Generator** | 6,000 users, 49,359 events, 2,960 orders across 12 monthly cohorts | [`src/generate_data.py`](src/generate_data.py) |
| **SQL Analytics Suite** | 7 SQL scripts covering schema, data audit, KPIs, funnel, cohorts, segmentation, and A/B test | [`sql/`](sql) |
| **Data Quality & Tests** | 20 automated Python checks + 6 `pytest` tests (SQL audit, funnel monotonicity, stats) | [`src/validate_data.py`](src/validate_data.py), [`tests/`](tests) |
| **Statistical Analysis & Charts** | Two-proportion z-test, 95% CIs, Welch t-test, and 4 exported Matplotlib/Seaborn visuals | [`src/analyze_and_plot.py`](src/analyze_and_plot.py), [`images/`](images) |
| **Power BI Dashboard Package** | Star-schema CSV exporter, 24 DAX measures, Power Query M script, and 6-page report guide | [`dashboard/`](dashboard), [`src/export_powerbi_tables.py`](src/export_powerbi_tables.py) |
| **Executive Summary** | Business findings and prioritized product recommendations | [`insights/executive_summary.md`](insights/executive_summary.md) |

<table>
<tr>
<td width="50%"><img src="images/01_conversion_funnel.png" alt="CartPulse Shopping and Checkout Funnel"></td>
<td width="50%"><img src="images/04_ab_test_results.png" alt="One-Page Express Checkout A/B Test Results"></td>
</tr>
<tr>
<td width="50%"><img src="images/02_cohort_retention_heatmap.png" alt="Monthly Signup Cohort Retention Heatmap"></td>
<td width="50%"><img src="images/03_channel_performance.png" alt="Conversion Rate and ARPU by Acquisition Channel"></td>
</tr>
</table>

---

## Business Questions

1. **Funnel Bottlenecks:** Where do users drop off between `app_visit` and `order_completed`?
2. **Acquisition & Platform Quality:** Which acquisition channels and platforms deliver the highest conversion rate and ARPU?
3. **Retention & Feature Adoption:** How do monthly signup cohorts retain at D1, D7, and D30, and how does retention vary with engagement feature adoption?
4. **Experimentation:** Did the **One-Page Express Checkout** variant improve order conversion and revenue per user enough to ship?

---

## Key Findings

| Metric | Value |
|---|---:|
| Registered users | 6,000 |
| Paying users | 2,316 (38.60%) |
| Completed orders | 2,960 |
| Simulated revenue | $159,008.80 |
| ARPU / AOV | $26.50 / $53.72 |
| D1 / D7 / D30 retention | 36.60% / 30.03% / 16.82% |

### 1. Biggest Funnel Leak: `Product View -> Add to Cart`
- **App Visit:** 6,000 users (100.0%)
- **Product View:** 5,737 users (95.6%)
- **Add to Cart:** 3,920 users (65.3%, **31.7% step drop-off**)
- **Checkout Started:** 3,054 users (50.9%)
- **Order Completed:** 2,316 users (38.6%)

### 2. Channel & Platform Unit Economics
- **Referral** leads all channels at **55.56% conversion** and **$44.20 ARPU**, followed by **Email** (46.98%, $34.04) and **Organic** (42.30%, $28.73). **Paid Social** lags at 29.53% conversion and $18.23 ARPU.
- **iOS** (48.45% conversion, $34.91 ARPU) and **Android** (39.64%, $26.63) significantly outperform **Web** (21.22%, $13.20).

### 3. Engagement Features & Retention (Observational)
Users who adopt `wishlist_save`, `price_alert_set`, or `express_pay_enabled` show higher Day 30 retention (12.36% with 0 features vs. 29.77% with all 3 features). Because feature adoption is self-selected, this is observational and warrants an A/B prompt test.

### 4. A/B Test Results: `one_page_express_checkout`
No Sample Ratio Mismatch detected (`control = 3,075`, `treatment = 2,925`, chi-square p = 0.0528).

| Metric | Control | Treatment | Difference |
|---|---:|---:|---:|
| Users | 3,075 | 2,925 | — |
| Converted users | 1,108 | 1,208 | — |
| Conversion rate | 36.03% | 41.30% | **+5.27 pp** (+14.62% relative) |
| 95% CI (conversion lift) | — | — | [2.80, 7.73] pp |
| Two-proportion z-test | — | — | z = 4.189, p = 0.000028 |
| ARPU | $24.45 | $28.66 | **+$4.21** (Welch t = 3.958, p = 0.000076) |

---

## How to Reproduce

Requires Python 3.10+.

```bash
git clone https://github.com/swathikarunakaran11-bit/product-analytics-case-study.git
cd product-analytics-case-study
pip install -r requirements.txt

python src/generate_data.py      # generates data/raw/*.csv (seed 2026)
python src/validate_data.py      # runs 20 automated data-quality checks
python src/build_database.py     # builds data/processed/cartpulse.db (SQLite)
python src/analyze_and_plot.py   # computes stats, exports 4 PNGs, writes insights
python src/export_powerbi_tables.py  # exports Power BI star-schema CSVs to dashboard/powerbi_data/
python -m pytest tests -v        # runs pytest validation & metric tests
python src/run_sql.py sql/03_funnel_analysis.sql
```

---

## Repository Structure

```text
product-analytics-case-study/
├── data/
│   ├── README.md                  # data dictionary
│   ├── raw/                       # users.csv, events.csv, orders.csv, experiments.csv
│   └── processed/                 # SQLite database (gitignored, built via script)
├── sql/                           # 00_schema.sql through 06_ab_testing.sql
├── src/                           # generator, validator, DB builder, SQL runner, analysis, Power BI exporter
├── dashboard/                     # Power BI star-schema CSVs, DAX measures, Power Query M, build guide
├── images/                        # 4 exported analytical charts
├── insights/                      # executive_summary.md
├── tests/                         # pytest data-quality & metrics test suite
├── LICENSE                        # MIT License
└── requirements.txt
```

---

**Swathi**  
GitHub: [swathikarunakaran11-bit](https://github.com/swathikarunakaran11-bit)
