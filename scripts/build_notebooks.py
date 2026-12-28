"""Generates the 7 notebooks in notebooks/ (run once: python scripts/build_notebooks.py)."""
import json
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "notebooks"
SETUP = '''import sys, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from src import data_loader, cleaning, features, stats_tests
from src.config import RAW_DIR, CLEAN_DIR
sns.set_theme(style="whitegrid"); pd.set_option("display.max_columns", 50)'''

LOAD_FEATS = '''# Bring data from SQL (falls back to cleaned CSVs if the database is not configured)
try:
    from src import db
    engine = db.get_engine()
    orders = db.read_sql(engine, "SELECT * FROM order_features", None)
    for c in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        orders[c] = pd.to_datetime(orders[c])
    print("Loaded from SQL")
except Exception as e:
    print("SQL unavailable -> using CSV:", type(e).__name__)
    orders = pd.read_csv(CLEAN_DIR / "order_features.csv", parse_dates=["order_purchase_timestamp"])
rev = orders[orders.is_revenue_order == 1]
orders.shape'''


def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t.strip().splitlines(True)}
def code(t): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t.strip().splitlines(True)}


def save(name, cells):
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 5}
    (NB / name).write_text(json.dumps(nb, indent=1), encoding="utf-8")


save("01_data_understanding.ipynb", [
    md("# 01 - Data Understanding\nBusiness context, the 9 tables, keys and relationships. See `docs/er_diagram.md` and `docs/data_dictionary.md`.\n\n**Questions to answer:** revenue/sales drivers, customer behaviour & retention, product & seller performance, delivery performance, satisfaction."),
    code(SETUP), code("raw = data_loader.load_raw(RAW_DIR)\ndata_loader.overview(raw)"),
    code("for name, df in raw.items():\n    print('=' * 20, name, df.shape)\n    display(df.dtypes.to_frame('dtype').T)\n    display(df.head(3))"),
    md("### Primary keys used\n`customers.customer_id`, `orders.order_id`, `order_items(order_id, order_item_id)`, `order_payments(order_id, payment_sequential)`, `order_reviews(review_id, order_id)`, `products.product_id`, `sellers.seller_id`, `geolocation.zip_prefix` (after de-duplication), `category_translation.product_category_name`."),
])

save("02_data_quality_analysis.ipynb", [
    md("# 02 - Data Quality Analysis"), code(SETUP),
    code("raw = data_loader.load_raw(RAW_DIR)\nq = data_loader.quality_report(raw)\nq"),
    md("### Invalid / inconsistent values"), code("data_loader.invalid_value_report(raw)"),
    md("### Missing values per column"),
    code("miss = {t: df.isna().sum()[lambda s: s > 0] for t, df in raw.items()}\nfor t, s in miss.items():\n    if len(s): print(t); display(s.to_frame('missing').assign(pct=lambda d: (d.missing / len(raw[t]) * 100).round(2)))"),
    md("### Potential outliers (1.5 x IQR)"),
    code("display(data_loader.iqr_outliers(raw['order_items'], ['price', 'freight_value']))\ndisplay(data_loader.iqr_outliers(raw['products'].dropna(), ['product_weight_g', 'product_photos_qty']))"),
    md("### Categorical consistency"),
    code("print(raw['orders'].order_status.value_counts())\nprint(raw['order_payments'].payment_type.value_counts())\nprint(raw['order_reviews'].review_score.value_counts().sort_index())"),
    md("**Findings:** see the tables above - e.g. geolocation has many rows per zip prefix (aggregated in cleaning), missing delivery dates for non-delivered orders (legitimate), missing product attributes, `not_defined` payment type."),
])

save("03_data_cleaning.ipynb", [
    md("# 03 - Data Cleaning & Preprocessing\nLogic lives in `src/cleaning.py` (reusable); this notebook runs it and checks the result."),
    code(SETUP),
    code("raw = data_loader.load_raw(RAW_DIR)\nclean = cleaning.clean_all(raw)\npd.DataFrame({'raw_rows': {k: len(v) for k, v in raw.items()}, 'clean_rows': {k: len(v) for k, v in clean.items()}})"),
    code("# sanity checks\nassert clean['orders'].order_id.is_unique and clean['customers'].customer_id.is_unique\nassert clean['order_items'].order_id.isin(clean['orders'].order_id).all()\nassert clean['order_reviews'].review_score.between(1, 5).all()\nprint('integrity checks passed'); clean['orders'].dtypes"),
    code("CLEAN_DIR.mkdir(parents=True, exist_ok=True)\nfor n, d in clean.items(): d.to_csv(CLEAN_DIR / f'{n}.csv', index=False)"),
    md("**Decisions:** duplicates dropped; dates parsed (impossible delivery dates -> NaT); text standardised; geolocation aggregated per zip; payments `not_defined` and non-positive prices removed; missing product attributes median-filled; missing category -> `unknown`; review comments filled with empty string; orphan child rows removed."),
])

save("04_sql_analysis.ipynb", [
    md("# 04 - SQL Analysis\nLoads cleaned data into the database (PK/FK constraints) and runs the analysis queries from `streamlit/queries.py`.\nConfigure credentials in `.env` (see `.env.example`)."),
    code(SETUP + "\nfrom src import db\nsys.path.insert(0, str(ROOT / 'streamlit'))\nimport queries as Q"),
    code("clean = {n: pd.read_csv(CLEAN_DIR / f'{n}.csv') for n in ['geolocation','category_translation','customers','sellers','products','orders','order_items','order_payments','order_reviews']}\nfor c in ['order_purchase_timestamp','order_approved_at','order_delivered_carrier_date','order_delivered_customer_date','order_estimated_delivery_date']:\n    clean['orders'][c] = pd.to_datetime(clean['orders'][c])\nfor c in ['shipping_limit_date']: clean['order_items'][c] = pd.to_datetime(clean['order_items'][c])\nfor c in ['review_creation_date','review_answer_timestamp']: clean['order_reviews'][c] = pd.to_datetime(clean['order_reviews'][c])\nclean['order_reviews'] = clean['order_reviews'].fillna({'review_comment_title': '', 'review_comment_message': ''})"),
    code("engine = db.get_engine()\ndb.create_schema(engine)\ndb.load_tables(engine, clean)\ndb.save_feature_tables(engine, {n: pd.read_csv(CLEAN_DIR / f'{n}.csv') for n in ['order_features','customer_features','seller_features']})\ndb.verify_load(engine, clean)"),
    md("### Business questions answered with SQL"),
    code("f = {'m1': '2016-09', 'm2': '2018-12', 'states': []}\ndef run(q): return db.read_sql(engine, q[0], dict(q[1]))\nfor name in ['kpis','monthly_revenue','revenue_by_category','top_products','sales_by_state','repeat_vs_new','top_customers','top_sellers','seller_ratings','delivery_summary','delivery_by_state','delay_vs_review','review_distribution']:\n    print('###', name); display(run(getattr(Q, name)(f)).head(10))"),
])

save("05_feature_engineering.ipynb", [
    md("# 05 - Feature Engineering\nOrder-level (total order value, delivery days, delivery delay, delivery status), customer-level (order count, total spending, AOV, repeat flag) and seller-level (revenue, order count) features. Code: `src/features.py`."),
    code(SETUP),
    code("clean = {n: pd.read_csv(CLEAN_DIR / f'{n}.csv') for n in ['customers','sellers','products','orders','order_items','order_payments','order_reviews']}\nfor c in ['order_purchase_timestamp','order_approved_at','order_delivered_carrier_date','order_delivered_customer_date','order_estimated_delivery_date']:\n    clean['orders'][c] = pd.to_datetime(clean['orders'][c])\nfeats = features.build_all_features(clean)\n{k: v.shape for k, v in feats.items()}"),
    code("feats['order_features'][['order_id','order_value','delivery_days','delivery_delay_days','delivery_status','review_score','primary_category']].head()"),
    code("feats['customer_features'].describe().T"), code("feats['seller_features'].describe().T"),
    code("for n, d in feats.items(): d.to_csv(CLEAN_DIR / f'{n}.csv', index=False)"),
])

save("06_eda.ipynb", [
    md("# 06 - Exploratory Data Analysis"), code(SETUP), code(LOAD_FEATS),
    md("## Univariate"),
    code("fig, ax = plt.subplots(2, 2, figsize=(13, 8))\nsns.countplot(x=orders.review_score.round(), ax=ax[0,0]); ax[0,0].set_title('Review score')\nsns.histplot(rev.order_value.clip(upper=rev.order_value.quantile(.99)), bins=50, ax=ax[0,1]); ax[0,1].set_title('Order value (99th pct cap)')\nsns.histplot(orders.delivery_days.dropna().clip(upper=60), bins=50, ax=ax[1,0]); ax[1,0].set_title('Delivery days')\norders.order_status.value_counts().plot.bar(ax=ax[1,1], title='Order status'); plt.tight_layout()"),
    md("## Distribution analysis"),
    code("print('skew order_value', rev.order_value.skew().round(2), '| after log1p', np.log1p(rev.order_value).skew().round(2))\nrev[['order_value','delivery_days','review_score','n_items']].describe().T"),
    md("## Bivariate"),
    code("d = orders[orders.delivery_status.isin(['On Time','Delayed'])]\nfig, ax = plt.subplots(1, 3, figsize=(16, 4))\nsns.barplot(data=d, x='delivery_status', y='review_score', ax=ax[0])\nsns.boxplot(data=d, x='review_score', y='delivery_days', showfliers=False, ax=ax[1])\ntop = rev.primary_category.value_counts().head(10).index\nsns.boxplot(data=rev[rev.primary_category.isin(top)], y='primary_category', x='order_value', showfliers=False, ax=ax[2]); plt.tight_layout()"),
    md("## Trend analysis"),
    code("m = rev.groupby('purchase_month').agg(revenue=('order_value','sum'), orders=('order_id','count'))\nm = m[m.orders >= 30]\nfig, ax = plt.subplots(figsize=(13, 4)); m.revenue.plot(ax=ax, marker='o'); ax.set_title('Monthly revenue'); plt.xticks(rotation=60)"),
    code("rev.groupby('purchase_dow').size().reindex(['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']).plot.bar(title='Orders by weekday')"),
    md("## Multivariate & correlation"),
    code("num = rev[['order_value','items_value','freight_total','n_items','delivery_days','delivery_delay_days','review_score','max_installments']]\nplt.figure(figsize=(9, 6)); sns.heatmap(num.corr(), annot=True, fmt='.2f', cmap='coolwarm', center=0)"),
    code("g = rev[rev.primary_payment_type.notna() & rev.delivery_status.isin(['On Time','Delayed'])]\nsns.catplot(data=g, x='primary_payment_type', y='review_score', hue='delivery_status', kind='bar', height=4, aspect=2)"),
    md("**Takeaways:** review score falls sharply with delivery delay; order value is right-skewed; revenue is seasonal with a clear growth trend; freight and order value are positively correlated."),
])

save("07_statistical_analysis.ipynb", [
    md("# 07 - Statistical Analysis\nFlow: hypothesis -> test -> assumptions -> p-value -> decision -> business insight. Code: `src/stats_tests.py`."),
    code(SETUP), code(LOAD_FEATS),
    code("results = stats_tests.run_all(orders)\nfrom IPython.display import Markdown\nMarkdown(stats_tests.to_markdown(results))"),
    code("print(results[2]['crosstab'])"),
    code("(ROOT / 'reports').mkdir(exist_ok=True)\n(ROOT / 'reports' / 'statistical_results.md').write_text(stats_tests.to_markdown(results), encoding='utf-8')"),
])
print("notebooks written")
