"""Step 6: create the SQL schema (PK/FK constraints), load cleaned data, verify."""
import pandas as pd
from sqlalchemy import (Column, DateTime, Float, ForeignKey, Integer, MetaData, String, Table, Text,
                        create_engine, event, text)
from .config import LOAD_ORDER, get_db_url

metadata = MetaData()
ID = String(40)

Table("geolocation", metadata,
      Column("geolocation_zip_code_prefix", Integer, primary_key=True),
      Column("geolocation_lat", Float), Column("geolocation_lng", Float),
      Column("geolocation_city", String(100)), Column("geolocation_state", String(5)))

Table("category_translation", metadata,
      Column("product_category_name", String(100), primary_key=True),
      Column("product_category_name_english", String(100)))

Table("customers", metadata,
      Column("customer_id", ID, primary_key=True),
      Column("customer_unique_id", ID, nullable=False, index=True),
      Column("customer_zip_code_prefix", Integer),   # not an FK: some prefixes are absent in geolocation
      Column("customer_city", String(100)), Column("customer_state", String(5)))

Table("sellers", metadata,
      Column("seller_id", ID, primary_key=True),
      Column("seller_zip_code_prefix", Integer),
      Column("seller_city", String(100)), Column("seller_state", String(5)))

Table("products", metadata,
      Column("product_id", ID, primary_key=True),
      Column("product_category_name", String(100)),   # not an FK: contains 'unknown'
      Column("product_name_length", Float), Column("product_description_length", Float),
      Column("product_photos_qty", Float), Column("product_weight_g", Float),
      Column("product_length_cm", Float), Column("product_height_cm", Float),
      Column("product_width_cm", Float), Column("product_category_name_english", String(100)))

Table("orders", metadata,
      Column("order_id", ID, primary_key=True),
      Column("customer_id", ID, ForeignKey("customers.customer_id"), nullable=False, index=True),
      Column("order_status", String(20)),
      Column("order_purchase_timestamp", DateTime), Column("order_approved_at", DateTime),
      Column("order_delivered_carrier_date", DateTime), Column("order_delivered_customer_date", DateTime),
      Column("order_estimated_delivery_date", DateTime))

Table("order_items", metadata,
      Column("order_id", ID, ForeignKey("orders.order_id"), primary_key=True),
      Column("order_item_id", Integer, primary_key=True),
      Column("product_id", ID, ForeignKey("products.product_id"), index=True),
      Column("seller_id", ID, ForeignKey("sellers.seller_id"), index=True),
      Column("shipping_limit_date", DateTime), Column("price", Float), Column("freight_value", Float))

Table("order_payments", metadata,
      Column("order_id", ID, ForeignKey("orders.order_id"), primary_key=True),
      Column("payment_sequential", Integer, primary_key=True),
      Column("payment_type", String(30)), Column("payment_installments", Integer),
      Column("payment_value", Float))

Table("order_reviews", metadata,
      Column("review_id", ID, primary_key=True),
      Column("order_id", ID, ForeignKey("orders.order_id"), primary_key=True),
      Column("review_score", Integer),
      Column("review_comment_title", Text), Column("review_comment_message", Text),
      Column("review_creation_date", DateTime), Column("review_answer_timestamp", DateTime))


def get_engine(url: str | None = None):
    engine = create_engine(url or get_db_url(), pool_pre_ping=True)
    if engine.dialect.name == "sqlite":  # SQLite ignores FKs unless asked
        @event.listens_for(engine, "connect")
        def _fk_on(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
    return engine


def create_schema(engine, drop_existing=True):
    if drop_existing:
        metadata.drop_all(engine)
    metadata.create_all(engine)


def _to_db_frame(df: pd.DataFrame) -> pd.DataFrame:
    return df.astype(object).where(df.notna(), None)


def load_tables(engine, tables: dict, chunksize=5000):
    for name in LOAD_ORDER:
        _to_db_frame(tables[name]).to_sql(name, engine, if_exists="append", index=False, chunksize=chunksize)


def save_feature_tables(engine, features: dict):
    for name, df in features.items():
        df.to_sql(name, engine, if_exists="replace", index=False, chunksize=5000)


def verify_load(engine, tables: dict) -> pd.DataFrame:
    """Compare row counts in the DataFrames vs the database."""
    rows = []
    with engine.connect() as conn:
        for name in LOAD_ORDER:
            n_db = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            rows.append({"table": name, "rows_df": len(tables[name]), "rows_db": n_db,
                         "match": len(tables[name]) == n_db})
    return pd.DataFrame(rows).set_index("table")


def read_sql(engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)
