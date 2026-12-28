"""Small helpers for formatting and charts."""
import pandas as pd
import plotly.express as px
import streamlit as st


def money(x) -> str:
    return "-" if pd.isna(x) else f"{x:,.0f}"


def kpi_row(items: list):
    """items = [(label, formatted_value), ...]"""
    cols = st.columns(len(items))
    for col, (label, value) in zip(cols, items):
        col.metric(label, value)


def bar(df, x, y, title, horizontal=False, color=None, **kw):
    fig = px.bar(df, x=y if horizontal else x, y=x if horizontal else y, title=title,
                 orientation="h" if horizontal else "v", color=color, **kw)
    if horizontal:
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
    return fig


def line(df, x, y, title, **kw):
    fig = px.line(df, x=x, y=y, title=title, markers=True, **kw)
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
    return fig


def insight(text: str):
    st.info(f"**Insight:** {text}")


def empty_guard(df) -> bool:
    if df is None or df.empty:
        st.warning("No data for the selected filters.")
        return True
    return False
