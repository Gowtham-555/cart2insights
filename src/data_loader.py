"""Step 3 & 4: load raw CSVs and run data-quality checks."""
from pathlib import Path
import pandas as pd
from .config import RAW_DIR, TABLE_MATCHERS

PRIMARY_KEYS = {
    "customers": ["customer_id"],
    "geolocation": ["geolocation_zip_code_prefix"],   # after de-duplication
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "order_reviews": ["review_id", "order_id"],
    "orders": ["order_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
}


def load_raw(raw_dir: Path = RAW_DIR) -> dict:
    """Load all 9 CSVs into a dict of DataFrames (file names are auto-matched)."""
    raw_dir = Path(raw_dir)
    files = {p.name.lower(): p for p in raw_dir.glob("*.csv")}
    tables = {}
    for table, match in TABLE_MATCHERS.items():
        hits = [p for n, p in files.items() if match(n)]
        if not hits:
            raise FileNotFoundError(f"No CSV for table '{table}' found in {raw_dir}")
        tables[table] = pd.read_csv(hits[0])
    return tables


def overview(tables: dict) -> pd.DataFrame:
    """Shape / memory overview for every table."""
    return pd.DataFrame({
        t: {"rows": df.shape[0], "cols": df.shape[1],
            "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 2)}
        for t, df in tables.items()}).T


def quality_report(tables: dict) -> pd.DataFrame:
    """One row per table: missing values, duplicates, PK uniqueness."""
    rows = []
    for t, df in tables.items():
        pk = [c for c in PRIMARY_KEYS[t] if c in df.columns]
        rows.append({
            "table": t, "rows": len(df),
            "missing_cells": int(df.isna().sum().sum()),
            "cols_with_missing": ", ".join(df.columns[df.isna().any()]) or "-",
            "full_row_duplicates": int(df.duplicated().sum()),
            "pk": "+".join(pk),
            "pk_duplicates": int(df.duplicated(subset=pk).sum()) if pk else None,
        })
    return pd.DataFrame(rows).set_index("table")


def invalid_value_report(t: dict) -> pd.DataFrame:
    """Domain checks: values that are logically invalid."""
    o, oi, op, r = t["orders"], t["order_items"], t["order_payments"], t["order_reviews"]
    ts = lambda s: pd.to_datetime(s, errors="coerce")
    checks = {
        "order_items.price <= 0": int((oi["price"] <= 0).sum()),
        "order_items.freight_value < 0": int((oi["freight_value"] < 0).sum()),
        "order_payments.payment_value < 0": int((op["payment_value"] < 0).sum()),
        "order_payments.payment_type == 'not_defined'": int((op["payment_type"] == "not_defined").sum()),
        "order_reviews.review_score not in 1..5": int((~r["review_score"].between(1, 5)).sum()),
        "orders delivered before purchase": int((ts(o["order_delivered_customer_date"]) < ts(o["order_purchase_timestamp"])).sum()),
        "orders: delivered but no delivery date": int(((o["order_status"] == "delivered") & o["order_delivered_customer_date"].isna()).sum()),
        "order_items without parent order": int((~oi["order_id"].isin(o["order_id"])).sum()),
    }
    return pd.Series(checks, name="count").to_frame()


def iqr_outliers(df: pd.DataFrame, cols) -> pd.DataFrame:
    """Potential outliers by the 1.5*IQR rule."""
    out = {}
    for c in cols:
        q1, q3 = df[c].quantile([.25, .75])
        iqr = q3 - q1
        mask = (df[c] < q1 - 1.5 * iqr) | (df[c] > q3 + 1.5 * iqr)
        out[c] = {"outliers": int(mask.sum()), "pct": round(mask.mean() * 100, 2),
                  "min": df[c].min(), "max": df[c].max()}
    return pd.DataFrame(out).T
