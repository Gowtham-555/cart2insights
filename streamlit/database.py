"""Database connection for the dashboard (credentials come from .env / environment, never hardcoded)."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import get_db_url  # noqa: E402


@st.cache_resource
def get_engine():
    return create_engine(get_db_url(), pool_pre_ping=True)


@st.cache_data(ttl=600, show_spinner=False)
def run_query(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SQL query. `params` is a tuple of (key, value) pairs so it is hashable for caching."""
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=dict(params))
