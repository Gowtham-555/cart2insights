"""Cart2Insights - interactive e-commerce dashboard.  Run:  streamlit run streamlit/app.py"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import queries as Q
from database import run_query
from utils import bar, empty_guard, insight, kpi_row, line, money

st.set_page_config(page_title="Cart2Insights", page_icon="🛒", layout="wide")
st.title("🛒 Cart2Insights: E-Commerce Performance Dashboard")


def get(q) -> pd.DataFrame:
    sql, params = q
    return run_query(sql, params)


# ---------------- sidebar filters ----------------
try:
    months = get(Q.MONTHS)["purchase_month"].tolist()
    all_states = get(Q.STATES)["customer_state"].tolist()
except Exception as exc:  # DB not ready
    st.error("Could not read the database. Run `python scripts/run_pipeline.py` first and check your .env.")
    st.exception(exc)
    st.stop()

st.sidebar.header("Filters")
m1, m2 = st.sidebar.select_slider("Purchase month range", options=months, value=(months[0], months[-1]))
states = st.sidebar.multiselect("Customer state", all_states, placeholder="All states")
flt = {"m1": m1, "m2": m2, "states": states}
st.sidebar.caption("Revenue = item price + freight, excluding canceled/unavailable orders.")

tabs = st.tabs(["Overview", "Sales", "Customers", "Sellers & Products", "Delivery", "Customer Experience", "Insights & Stats"])

# ---------------- 1. overview ----------------
with tabs[0]:
    k = get(Q.kpis(flt)).iloc[0]
    sellers = get(Q.total_sellers(flt)).iloc[0, 0]
    kpi_row([("Total Revenue", money(k.total_revenue)), ("Total Orders", f"{int(k.total_orders or 0):,}"),
             ("Total Customers", f"{int(k.total_customers or 0):,}"), ("Total Sellers", f"{int(sellers or 0):,}"),
             ("Avg Order Value", f"{(k.avg_order_value or 0):,.2f}"), ("Avg Review Score", f"{(k.avg_review_score or 0):.2f} ⭐")])
    m = get(Q.monthly_revenue(flt))
    if not empty_guard(m):
        st.plotly_chart(line(m, "purchase_month", "revenue", "Monthly revenue"), use_container_width=True)

# ---------------- 2. sales ----------------
with tabs[1]:
    m = get(Q.monthly_revenue(flt))
    if not empty_guard(m):
        c1, c2 = st.columns(2)
        c1.plotly_chart(line(m, "purchase_month", "revenue", "Monthly revenue trend"), use_container_width=True)
        c2.plotly_chart(px.bar(m, x="purchase_month", y="mom_growth_pct", title="Month-over-month growth (%)"), use_container_width=True)
        best = m.loc[m["revenue"].idxmax()]
        insight(f"Peak month is {best.purchase_month} with revenue of {money(best.revenue)}.")
        cat = get(Q.revenue_by_category(flt))
        prod = get(Q.top_products(flt))
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar(cat, "category", "revenue", "Revenue by category (top 15)", horizontal=True), use_container_width=True)
        c2.dataframe(prod, use_container_width=True, hide_index=True)
        st.caption("Top-selling products by units sold")
        if not cat.empty:
            insight(f"{cat.iloc[0].category} leads with {cat.iloc[0].revenue_share_pct:.1f}% of item revenue.")
        loc = get(Q.sales_by_state(flt))
        st.plotly_chart(bar(loc, "state", "revenue", "Sales by customer state"), use_container_width=True)

# ---------------- 3. customers ----------------
with tabs[2]:
    dist = get(Q.customer_by_state(flt))
    if not empty_guard(dist):
        sp = get(Q.customer_spending(flt))
        rv = get(Q.repeat_vs_new(flt))
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar(dist, "state", "customers", "Customer distribution by state"), use_container_width=True)
        c2.plotly_chart(px.histogram(sp[sp.total_spending < sp.total_spending.quantile(.99)], x="total_spending", nbins=50,
                                     title="Customer spending distribution (99th pct cut)"), use_container_width=True)
        c1, c2 = st.columns(2)
        c1.plotly_chart(px.pie(rv, names="customer_type", values="customers", title="Repeat vs new customers", hole=.4), use_container_width=True)
        c2.plotly_chart(px.pie(rv, names="customer_type", values="revenue", title="Revenue share", hole=.4), use_container_width=True)
        rep = rv[rv.customer_type == "Repeat"]
        rate = (rep.customers.sum() / rv.customers.sum()) if len(rv) else 0
        insight(f"{rate:.1%} of customers are repeat buyers. Retention campaigns are the main growth lever when this is low.")
        st.subheader("Top customers")
        st.dataframe(get(Q.top_customers(flt)), use_container_width=True, hide_index=True)

# ---------------- 4. sellers & products ----------------
with tabs[3]:
    ts = get(Q.top_sellers(flt))
    if not empty_guard(ts):
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar(ts.assign(seller=ts.seller_id.str[:8]), "seller", "seller_revenue", "Top 10 sellers by revenue", horizontal=True), use_container_width=True)
        dist = get(Q.seller_revenue_distribution(flt)).sort_values("revenue", ascending=False)
        dist["cum_share"] = dist.revenue.cumsum() / dist.revenue.sum()
        top10 = dist.head(max(1, int(len(dist) * .1))).revenue.sum() / dist.revenue.sum()
        c2.plotly_chart(px.histogram(dist, x="revenue", nbins=40, title="Seller revenue distribution"), use_container_width=True)
        insight(f"The top 10% of sellers generate {top10:.1%} of seller revenue.")
        st.subheader("Seller ratings (min. 5 orders)")
        st.dataframe(get(Q.seller_ratings(flt)), use_container_width=True, hide_index=True)
        st.subheader("Category performance")
        cp = get(Q.category_performance(flt))
        if not cp.empty:
            st.plotly_chart(px.scatter(cp, x="revenue", y="avg_review", size="items_sold", hover_name="category",
                                       title="Category revenue vs average review"), use_container_width=True)

# ---------------- 5. delivery ----------------
with tabs[4]:
    ds = get(Q.delivery_summary(flt))
    if not empty_guard(ds) and pd.notna(ds.iloc[0].avg_delivery_days):
        d = ds.iloc[0]
        kpi_row([("Avg delivery time (days)", f"{d.avg_delivery_days:.1f}"), ("Avg estimated (days)", f"{d.avg_estimated_days:.1f}"),
                 ("Delayed orders", f"{d.delayed_rate:.1%}")])
        otd = get(Q.on_time_vs_delayed(flt))
        dbs = get(Q.delivery_by_state(flt))
        dvr = get(Q.delay_vs_review(flt))
        c1, c2 = st.columns(2)
        c1.plotly_chart(px.pie(otd, names="delivery_status", values="orders", title="On-time vs delayed", hole=.4), use_container_width=True)
        c2.plotly_chart(bar(dbs, "state", "avg_delivery_days", "Average delivery days by state"), use_container_width=True)
        st.plotly_chart(bar(dvr, "delay_bucket", "avg_review", "Delivery delay vs average review score"), use_container_width=True)
        if len(dvr) > 1:
            insight(f"Orders delivered {dvr.iloc[-1].delay_bucket[3:]} score {dvr.iloc[-1].avg_review:.2f} vs {dvr.iloc[0].avg_review:.2f} for the earliest bucket.")

# ---------------- 6. customer experience ----------------
with tabs[5]:
    rd = get(Q.review_distribution(flt))
    if not empty_guard(rd):
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar(rd, "score", "orders", "Review score distribution"), use_container_width=True)
        rc = get(Q.reviews_by_category(flt))
        c2.plotly_chart(bar(rc.head(15), "category", "avg_review", "Lowest-rated categories (min 30 orders)", horizontal=True), use_container_width=True)
        rv = get(Q.rating_vs_delivery(flt))
        st.plotly_chart(bar(rv, "score", "avg_delivery_days", "Average delivery days by review score"), use_container_width=True)
        insight("Low ratings coincide with longer delivery times; check the lowest-rated categories for product or seller issues.")

# ---------------- 7. insights & stats ----------------
with tabs[6]:
    reports = Path(__file__).resolve().parents[1] / "reports"
    for fname, title in [("business_insights.md", "Business insights"), ("statistical_results.md", "Statistical tests")]:
        p = reports / fname
        with st.expander(title, expanded=(fname == "business_insights.md")):
            st.markdown(p.read_text(encoding="utf-8") if p.exists() else "Run the pipeline to generate this report.")
