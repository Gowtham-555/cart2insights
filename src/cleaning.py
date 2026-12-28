"""Step 5: cleaning & preprocessing. Each function takes a raw DataFrame and returns a clean one."""
import numpy as np
import pandas as pd

ORDER_DATE_COLS = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                   "order_delivered_customer_date", "order_estimated_delivery_date"]
VALID_STATUS = {"delivered", "shipped", "canceled", "unavailable", "invoiced",
                "processing", "created", "approved"}


def _text(s: pd.Series, case="lower") -> pd.Series:
    s = s.astype("string").str.strip()
    return s.str.lower() if case == "lower" else s.str.upper()


def clean_customers(df):
    df = df.drop_duplicates().copy()
    df["customer_city"] = _text(df["customer_city"])
    df["customer_state"] = _text(df["customer_state"], "upper")
    df["customer_zip_code_prefix"] = pd.to_numeric(df["customer_zip_code_prefix"], errors="coerce").astype("Int64")
    return df.drop_duplicates("customer_id")


def clean_geolocation(df):
    """Raw table has many rows per zip prefix -> aggregate to one row per prefix (valid PK)."""
    df = df.dropna(subset=["geolocation_zip_code_prefix"]).copy()
    df = df[df["geolocation_lat"].between(-90, 90) & df["geolocation_lng"].between(-180, 180)]
    df["geolocation_city"] = _text(df["geolocation_city"])
    df["geolocation_state"] = _text(df["geolocation_state"], "upper")
    mode = lambda s: s.mode().iat[0] if not s.mode().empty else pd.NA
    g = df.groupby("geolocation_zip_code_prefix").agg(
        geolocation_lat=("geolocation_lat", "mean"), geolocation_lng=("geolocation_lng", "mean"),
        geolocation_city=("geolocation_city", mode), geolocation_state=("geolocation_state", mode)).reset_index()
    g["geolocation_zip_code_prefix"] = g["geolocation_zip_code_prefix"].astype(int)
    return g


def clean_sellers(df):
    df = df.drop_duplicates().copy()
    df["seller_city"] = _text(df["seller_city"])
    df["seller_state"] = _text(df["seller_state"], "upper")
    return df.drop_duplicates("seller_id")


def clean_category_translation(df):
    df = df.drop_duplicates().copy()
    for c in df.columns:
        df[c] = _text(df[c])
    return df.drop_duplicates("product_category_name")


def clean_products(df, translation):
    df = df.drop_duplicates("product_id").copy()
    df = df.rename(columns={"product_name_lenght": "product_name_length",
                            "product_description_lenght": "product_description_length"})
    df["product_category_name"] = _text(df["product_category_name"]).fillna("unknown")
    df = df.merge(translation, on="product_category_name", how="left")
    # categories missing a translation fall back to the Portuguese name; 'unknown' stays 'unknown'
    df["product_category_name_english"] = df["product_category_name_english"].fillna(df["product_category_name"])
    for c in ["product_name_length", "product_description_length", "product_photos_qty"]:
        df[c] = df[c].fillna(df[c].median())
    for c in ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]:
        df.loc[df[c] <= 0, c] = np.nan
        df[c] = df[c].fillna(df[c].median())
    return df


def clean_orders(df):
    df = df.drop_duplicates("order_id").copy()
    for c in ORDER_DATE_COLS:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["order_status"] = _text(df["order_status"])
    df = df[df["order_status"].isin(VALID_STATUS)]
    # logically impossible dates -> NaT (kept as missing rather than dropping the order)
    bad = df["order_delivered_customer_date"] < df["order_purchase_timestamp"]
    df.loc[bad, "order_delivered_customer_date"] = pd.NaT
    return df.dropna(subset=["order_purchase_timestamp", "customer_id"])


def clean_order_items(df):
    df = df.drop_duplicates().copy()
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")
    df = df[(df["price"] > 0) & (df["freight_value"] >= 0)]
    return df.drop_duplicates(["order_id", "order_item_id"])


def clean_order_payments(df):
    df = df.drop_duplicates().copy()
    df["payment_type"] = _text(df["payment_type"])
    df = df[(df["payment_type"] != "not_defined") & (df["payment_value"] >= 0)]
    df["payment_installments"] = df["payment_installments"].clip(lower=1)
    return df.drop_duplicates(["order_id", "payment_sequential"])


def clean_order_reviews(df):
    df = df.drop_duplicates().copy()
    for c in ["review_creation_date", "review_answer_timestamp"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df = df[df["review_score"].between(1, 5)]
    df["review_score"] = df["review_score"].astype(int)
    for c in ["review_comment_title", "review_comment_message"]:
        df[c] = df[c].fillna("").astype(str).str.strip()
    return df.drop_duplicates(["review_id", "order_id"])


def clean_all(raw: dict) -> dict:
    """Clean every table and enforce referential integrity (children must have parents)."""
    t = {}
    t["geolocation"] = clean_geolocation(raw["geolocation"])
    t["category_translation"] = clean_category_translation(raw["category_translation"])
    t["customers"] = clean_customers(raw["customers"])
    t["sellers"] = clean_sellers(raw["sellers"])
    t["products"] = clean_products(raw["products"], t["category_translation"])
    orders = clean_orders(raw["orders"])
    t["orders"] = orders[orders["customer_id"].isin(t["customers"]["customer_id"])]
    oi = clean_order_items(raw["order_items"])
    t["order_items"] = oi[oi["order_id"].isin(t["orders"]["order_id"])
                          & oi["product_id"].isin(t["products"]["product_id"])
                          & oi["seller_id"].isin(t["sellers"]["seller_id"])]
    for name, fn in [("order_payments", clean_order_payments), ("order_reviews", clean_order_reviews)]:
        d = fn(raw[name])
        t[name] = d[d["order_id"].isin(t["orders"]["order_id"])]
    return t
