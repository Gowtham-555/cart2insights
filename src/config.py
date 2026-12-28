"""Central configuration. Credentials come from environment variables / .env only."""
import os
from pathlib import Path
from urllib.parse import quote_plus

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv is optional
    pass

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "cleaned"
REPORT_DIR = ROOT / "reports"


def get_db_url() -> str:
    """Build the SQLAlchemy URL from env vars (no hardcoded credentials)."""
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    user = os.getenv("DB_USER")
    if not user:
        # Safe fallback so the project runs out-of-the-box for demos.
        return f"sqlite:///{ROOT / 'cart2insights.db'}"
    pwd = quote_plus(os.getenv("DB_PASSWORD", ""))
    dialect = os.getenv("DB_DIALECT", "mysql+pymysql")
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "cart2insights")
    return f"{dialect}://{user}:{pwd}@{host}:{port}/{name}"


# How each of the 9 tables is recognised from the raw file names (Olist-style).
def _is(*must, none=()):
    return lambda n: all(m in n for m in must) and not any(x in n for x in none)

TABLE_MATCHERS = {
    "customers": _is("customers"),
    "geolocation": _is("geolocation"),
    "order_items": _is("order_items"),
    "order_payments": _is("order_payments"),
    "order_reviews": _is("order_reviews"),
    "orders": _is("orders", none=("order_items", "order_payments", "order_reviews")),
    "products": _is("products", none=("translation", "category_name")),
    "sellers": _is("sellers"),
    "category_translation": _is("translation"),
}

# Load order = parents before children (needed for foreign keys).
LOAD_ORDER = ["geolocation", "category_translation", "customers", "sellers", "products",
              "orders", "order_items", "order_payments", "order_reviews"]
