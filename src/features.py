"""Step 7: feature engineering (order, customer and seller level)."""
import numpy as np
import pandas as pd

NON_REVENUE = ["canceled", "unavailable"]
DAY = 86400


def build_order_features(t: dict) -> pd.DataFrame:
    oi = t["order_items"].merge(t["products"][["product_id", "product_category_name_english"]], on="product_id", how="left")
    totals = oi.groupby("order_id").agg(items_value=("price", "sum"), freight_total=("freight_value", "sum"),
                                        n_items=("order_item_id", "count"), n_sellers=("seller_id", "nunique"))
    top_item = (oi.sort_values("price", ascending=False).drop_duplicates("order_id")
                .set_index("order_id")[["product_category_name_english", "seller_id"]]
                .rename(columns={"product_category_name_english": "primary_category", "seller_id": "primary_seller_id"}))

    pay = t["order_payments"]
    pay_tot = pay.groupby("order_id").agg(payment_total=("payment_value", "sum"),
                                          max_installments=("payment_installments", "max"))
    pay_main = (pay.sort_values("payment_value", ascending=False).drop_duplicates("order_id")
                .set_index("order_id")[["payment_type"]].rename(columns={"payment_type": "primary_payment_type"}))
    rev = t["order_reviews"].groupby("order_id").agg(review_score=("review_score", "mean"))

    o = t["orders"].merge(t["customers"][["customer_id", "customer_unique_id", "customer_city", "customer_state"]],
                          on="customer_id", how="left")
    o = o.set_index("order_id").join([totals, top_item, pay_tot, pay_main, rev]).reset_index()

    o["n_items"] = o["n_items"].fillna(0).astype(int)
    o["order_value"] = o["items_value"] + o["freight_total"]               # Total order value
    o["delivery_days"] = (o["order_delivered_customer_date"] - o["order_purchase_timestamp"]).dt.total_seconds() / DAY
    o["estimated_days"] = (o["order_estimated_delivery_date"] - o["order_purchase_timestamp"]).dt.total_seconds() / DAY
    o["delivery_delay_days"] = (o["order_delivered_customer_date"] - o["order_estimated_delivery_date"]).dt.total_seconds() / DAY
    delivered = o["order_delivered_customer_date"].notna()
    o["is_delayed"] = np.where(delivered, (o["delivery_delay_days"] > 0).astype(float), np.nan)
    o["delivery_status"] = np.select([~delivered, o["delivery_delay_days"] > 0], ["Not Delivered", "Delayed"], "On Time")
    o["purchase_month"] = o["order_purchase_timestamp"].dt.strftime("%Y-%m")
    o["purchase_year"] = o["order_purchase_timestamp"].dt.year
    o["purchase_dow"] = o["order_purchase_timestamp"].dt.day_name()
    o["is_revenue_order"] = (~o["order_status"].isin(NON_REVENUE) & o["order_value"].notna()).astype(int)
    return o


def build_customer_features(orders: pd.DataFrame) -> pd.DataFrame:
    r = orders[orders["is_revenue_order"] == 1]
    c = r.groupby("customer_unique_id").agg(
        order_count=("order_id", "nunique"), total_spending=("order_value", "sum"),
        first_order=("order_purchase_timestamp", "min"), last_order=("order_purchase_timestamp", "max"),
        customer_state=("customer_state", "last"), customer_city=("customer_city", "last"),
        avg_review_score=("review_score", "mean")).reset_index()
    c["avg_order_value"] = c["total_spending"] / c["order_count"]
    c["is_repeat_customer"] = (c["order_count"] > 1).astype(int)
    return c


def build_seller_features(t: dict, orders: pd.DataFrame) -> pd.DataFrame:
    ok = orders[orders["is_revenue_order"] == 1][["order_id", "review_score", "delivery_days", "is_delayed"]]
    oi = t["order_items"].merge(ok, on="order_id").merge(t["sellers"], on="seller_id")
    s = oi.groupby("seller_id").agg(
        seller_revenue=("price", "sum"), seller_order_count=("order_id", "nunique"),
        items_sold=("order_item_id", "count"), avg_review_score=("review_score", "mean"),
        avg_delivery_days=("delivery_days", "mean"), delay_rate=("is_delayed", "mean"),
        seller_state=("seller_state", "first"), seller_city=("seller_city", "first")).reset_index()
    s["avg_item_price"] = s["seller_revenue"] / s["items_sold"]
    return s


def build_all_features(t: dict) -> dict:
    o = build_order_features(t)
    return {"order_features": o, "customer_features": build_customer_features(o),
            "seller_features": build_seller_features(t, o)}
