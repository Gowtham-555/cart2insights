# Cart2Insights: Decoding E-Commerce Performance

An end-to-end analytics project on a 9-table e-commerce dataset (customers, orders, order items, payments, reviews, products, sellers, geolocation, category translation).

**Pandas cleaning -> MySQL -> feature engineering -> EDA -> hypothesis tests -> SQL analysis -> Streamlit dashboard -> business insights**

## Key findings

| Finding | Evidence |
|---|---|
| Delivery delay is the biggest satisfaction lever | Delayed orders average **2.27 stars vs 4.29** on time (Welch t-test p < 0.001, Cohen's d = -1.47) |
| Retention is weak | Only **3.0%** of customers order more than once (2,801 of 93,358) |
| Revenue is concentrated | SP is about **38%** of revenue, SP + RJ + MG about **63%** |
| Seller revenue is highly skewed | Median seller revenue 846 vs mean 4,452 (2,970 sellers) |
| Category matters moderately | ANOVA significant, eta squared = 0.066 (medium) |
| Payment method barely matters | Chi-square significant but Cramer's V = 0.039; vouchers are the exception (4.7% canceled vs about 0.5% for others) |
| Growth plateaued in 2018 | Monthly revenue peaked in 2017-11 and stayed near 1M after that |

Full write-ups: [`reports/business_insights.md`](reports/business_insights.md) and [`reports/statistical_results.md`](reports/statistical_results.md).

## Setup

1. Install the dependencies and copy the environment file:
   ```bash
   pip install -r requirements.txt
   cp .env.example .env      # then put your own MySQL password in .env
   ```
   `.env` is git-ignored. Never commit real credentials.
2. Put the 9 raw CSV files into `data/raw/`.
3. Create a MySQL 8+ server (a local MySQL Workbench setup works). The schema is in `sql/schema.sql`.
4. Run the notebooks in order (see below).
5. Start the dashboard from the project root:
   ```bash
   streamlit run streamlit/app.py
   ```

## Project structure

| Path | Purpose |
|---|---|
| `notebooks/01_data_understanding` | Business problem, tables, columns, data dictionary |
| `notebooks/02_data_quality_analysis` | Missing values, duplicates, primary keys, invalid values, outliers |
| `notebooks/03_data_cleaning` | Cleaning; saves cleaned CSVs to `data/cleaned/` |
| `notebooks/04_sql_analysis` | Loads cleaned data into MySQL and runs the SQL business analysis |
| `notebooks/05_feature_engineering` | Order, customer and seller features saved as `order_features`, `customer_features`, `seller_features` |
| `notebooks/06_eda` | Univariate, bivariate, trend and correlation analysis |
| `notebooks/07_statistical_analysis` | t-test, ANOVA and chi-square |
| `sql/schema.sql` | Database and 9 tables with primary and foreign keys |
| `sql/analysis_queries.sql` | 14 business queries (joins, HAVING, subquery, CTEs, window functions) |
| `streamlit/` | Dashboard: `app.py`, `database.py`, `queries.py` (all dashboard SQL), `utils.py` |
| `docs/` | ER diagram and data dictionary |
| `reports/` | Insights, statistical results, data quality reports and `figures/` |

## Methodology

1. **Data quality:** missing values, duplicates, primary-key uniqueness, invalid values and IQR outliers.
2. **Cleaning:** dates converted, text standardised, geolocation reduced to one row per zip prefix, invalid payments removed, product attributes imputed.
3. **SQL:** schema with primary and foreign keys, loaded in parent-to-child order, row counts verified.
4. **Features:** total order value, delivery days, delivery delay, customer order count, spending and repeat flag, seller revenue and order count.
5. **Statistics (alpha = 0.05):** each test states the hypothesis, checks assumptions, reports the p-value and an effect size, and ends with a business meaning.
6. **Dashboard:** six sections plus an insights tab, filtered by month range and customer state.

## Dashboard sections

Overview, Sales, Customers, Sellers & Products, Delivery, Customer Experience and Insights & Stats.

## Charts

Charts from the EDA notebook are saved in `reports/figures/`:

| | |
|---|---|
| ![Distributions](reports/figures/06_univariate.png) | ![Monthly revenue](reports/figures/06_monthly_revenue.png) |
| ![Delay vs review](reports/figures/06_delay_vs_review.png) | ![Top states](reports/figures/06_top_states.png) |
| ![Correlation](reports/figures/06_correlation.png) | |

## Definitions

- **Revenue in SQL queries** is the item price of delivered orders (13.22M). **The dashboard** shows price plus freight (about 15.4M) for non-canceled orders.
- **Delayed** in the dashboard and t-test means delivered at least one full day after the estimated date. The SQL exploration compares exact timestamps, so its counts differ slightly (7,661 vs 6,381 delayed orders).
- **Repeat customer** means a customer (`customer_unique_id`) with more than one delivered order.
- Data before January 2017 has very few orders, so 2016 growth rates are not meaningful.

## Data quality notes

- Geolocation had 261,831 duplicate rows and was aggregated per zip prefix.
- 547 orders have more than one review. All reviews are stored and the latest one is used for order-level analysis.
- 8 delivered orders have no delivery date. They are kept and excluded only from delivery analysis.
- 9 invalid payments (value 0 or `not_defined`) were removed.
- 610 products without a category are labelled `unknown`.
- Price and freight outliers were kept because they reflect real high-value items and long-distance shipping.

## Tools

Python, Pandas, NumPy, SciPy, SQLAlchemy, MySQL, Matplotlib, Seaborn, Plotly and Streamlit.