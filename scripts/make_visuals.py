"""Generate presentation-ready charts into reports/figures/ (reads data/cleaned/*.csv from run_pipeline.py)."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
CLEAN, OUT = ROOT / "data" / "cleaned", ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
sns.set_theme(style="whitegrid", context="talk", palette="viridis")
BLUE, RED, GREEN = "#2a6f97", "#c1121f", "#2d936c"
fmt_k = mt.FuncFormatter(lambda x, _: f"{x / 1e6:.1f}M" if abs(x) >= 1e6 else f"{x / 1e3:.0f}k" if abs(x) >= 1e3 else f"{x:.0f}")

o = pd.read_csv(CLEAN / "order_features.csv", parse_dates=["order_purchase_timestamp"])
c = pd.read_csv(CLEAN / "customer_features.csv")
s = pd.read_csv(CLEAN / "seller_features.csv")
items = pd.read_csv(CLEAN / "order_items.csv").merge(
    pd.read_csv(CLEAN / "products.csv")[["product_id", "product_category_name_english"]], on="product_id")
rev = o[o.is_revenue_order == 1]
deliv = o[o.delivery_status.isin(["On Time", "Delayed"])]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("saved", name)


def f_monthly(ax=None, standalone=True):
    m = rev.groupby("purchase_month").agg(revenue=("order_value", "sum"), orders=("order_id", "count"))
    m = m[m.orders >= 100]
    fig, ax = (plt.subplots(figsize=(12, 5)) if ax is None else (None, ax))
    xs = np.arange(len(m))
    ax.plot(xs, m.revenue.values, marker="o", color=BLUE, lw=2.5)
    ax.fill_between(xs, m.revenue.values, alpha=.12, color=BLUE)
    i = int(np.argmax(m.revenue.values))
    ax.annotate(f"Peak {m.index[i]}: {m.revenue.max() / 1e6:.2f}M", (i, m.revenue.max()), xytext=(-170, -60),
                textcoords="offset points", arrowprops=dict(arrowstyle="->", color="black", lw=1.5), fontsize=12)
    ax.set_xticks(xs[::2]); ax.set_xticklabels(m.index[::2], rotation=60, fontsize=10)
    ax.set_title("Monthly revenue"); ax.yaxis.set_major_formatter(fmt_k)
    if standalone: save(fig, "01_monthly_revenue")


def f_category(ax=None, standalone=True):
    cat = items.groupby("product_category_name_english").price.sum().nlargest(10).sort_values()
    fig, ax = (plt.subplots(figsize=(10, 6)) if ax is None else (None, ax))
    ax.barh(cat.index, cat.values, color=sns.color_palette("viridis", 10)); ax.xaxis.set_major_formatter(fmt_k)
    ax.set_title("Top 10 categories by revenue")
    if standalone: save(fig, "02_top_categories")


def f_state(ax=None, standalone=True):
    st = rev.groupby("customer_state").order_id.count().nlargest(10)
    fig, ax = (plt.subplots(figsize=(10, 5)) if ax is None else (None, ax))
    sns.barplot(x=st.index, y=st.values, ax=ax, color=BLUE); ax.yaxis.set_major_formatter(fmt_k)
    ax.set_title("Orders by customer state (top 10)"); ax.set_xlabel("")
    if standalone: save(fig, "03_orders_by_state")


def f_reviews(ax=None, standalone=True):
    r = o.review_score.round().value_counts(normalize=True).sort_index() * 100
    fig, ax = (plt.subplots(figsize=(8, 5)) if ax is None else (None, ax))
    bars = ax.bar(r.index.astype(int), r.values, color=[RED, "#e07a5f", "#f2cc8f", "#81b29a", GREEN])
    for b, v in zip(bars, r.values): ax.text(b.get_x() + b.get_width() / 2, v + .5, f"{v:.1f}%", ha="center", fontsize=12)
    ax.set_title("Review score distribution (% of orders)"); ax.set_xlabel("Stars"); ax.set_ylabel("%")
    if standalone: save(fig, "04_review_distribution")


def f_delay_review(ax=None, standalone=True):
    b = pd.cut(deliv.delivery_delay_days, [-np.inf, -7, 0, 3, 7, np.inf],
               labels=["7+d\nearly", "0-7d\nearly", "1-3d\nlate", "4-7d\nlate", "8+d\nlate"])
    g = deliv.groupby(b, observed=True).review_score.mean()
    fig, ax = (plt.subplots(figsize=(9, 5)) if ax is None else (None, ax))
    bars = ax.bar(g.index.astype(str), g.values, color=[GREEN, GREEN, "#f2cc8f", "#e07a5f", RED])
    for bb, v in zip(bars, g.values): ax.text(bb.get_x() + bb.get_width() / 2, v + .05, f"{v:.2f}", ha="center", fontsize=12)
    ax.set_ylim(0, 5); ax.set_title("Late delivery drives low ratings"); ax.set_ylabel("Avg review score")
    if standalone: save(fig, "05_delay_vs_review")


def f_delivery_state(standalone=True):
    d = rev.groupby("customer_state").agg(days=("delivery_days", "mean"), n=("order_id", "count"))
    d = d[d.n >= 100].sort_values("days")
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(d.index, d.days, color=plt.cm.RdYlGn_r((d.days - d.days.min()) / (d.days.max() - d.days.min())))
    ax.set_title("Average delivery days by state (n >= 100)"); ax.set_xlabel("days")
    if standalone: save(fig, "06_delivery_by_state")


def f_repeat(ax=None, standalone=True):
    rep = c.is_repeat_customer.map({0: "One-time", 1: "Repeat"})
    cnt = rep.value_counts()
    spend = c.groupby(rep).total_spending.sum()
    fig, axs = plt.subplots(1, 2, figsize=(11, 5)) if ax is None else (None, ax)
    for a, d, t in zip(axs, [cnt, spend], ["Customers", "Revenue"]):
        a.pie(d.values, labels=d.index, autopct="%1.1f%%", colors=[BLUE, RED], startangle=90, wedgeprops=dict(width=.45))
        a.set_title(t)
    if standalone: fig.suptitle("Repeat vs one-time customers"); save(fig, "07_repeat_customers")


def f_pareto(ax=None, standalone=True):
    sr = s.seller_revenue.sort_values(ascending=False).reset_index(drop=True)
    cum = sr.cumsum() / sr.sum() * 100
    x = (np.arange(len(sr)) + 1) / len(sr) * 100
    fig, ax = (plt.subplots(figsize=(9, 5)) if ax is None else (None, ax))
    ax.plot(x, cum, color=BLUE, lw=3); ax.plot([0, 100], [0, 100], "--", color="grey")
    k = cum.iloc[max(1, int(len(sr) * .1)) - 1]
    ax.axvline(10, color=RED, ls=":"); ax.text(12, k - 12, f"Top 10% of sellers\n= {k:.0f}% of revenue", color=RED, fontsize=13)
    ax.set_title("Seller revenue concentration"); ax.set_xlabel("% of sellers"); ax.set_ylabel("cumulative % of revenue")
    if standalone: save(fig, "08_seller_pareto")


def f_payment(standalone=True):
    p = o.primary_payment_type.value_counts(normalize=True) * 100
    a = rev.groupby("primary_payment_type").order_value.mean().reindex(p.index)
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    sns.barplot(x=p.index, y=p.values, ax=ax[0], color=BLUE); ax[0].set_title("Payment method share (%)"); ax[0].set_xlabel("")
    sns.barplot(x=a.index, y=a.values, ax=ax[1], color=GREEN); ax[1].set_title("Average order value"); ax[1].set_xlabel("")
    for a_ in ax: a_.tick_params(axis="x", rotation=20, labelsize=12)
    if standalone: save(fig, "09_payments")


def f_heatmap(standalone=True):
    cols = ["order_value", "freight_total", "n_items", "delivery_days", "delivery_delay_days", "review_score", "max_installments"]
    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(rev[cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax, annot_kws={"size": 11})
    ax.set_title("Correlation matrix"); ax.tick_params(labelsize=11)
    if standalone: save(fig, "10_correlation_heatmap")


def f_value_dist(standalone=True):
    v = rev.order_value.dropna()
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    sns.histplot(v.clip(upper=v.quantile(.99)), bins=60, ax=ax[0], color=BLUE); ax[0].set_title("Order value (cap at 99th pct)")
    sns.histplot(np.log1p(v), bins=60, ax=ax[1], color=GREEN); ax[1].set_title("log(1 + order value)")
    if standalone: save(fig, "11_order_value_distribution")


def f_weekday(standalone=True):
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    w = rev.groupby("purchase_dow").size().reindex(order)
    fig, ax = plt.subplots(figsize=(10, 5)); ax.bar([d[:3] for d in order], w.values, color=BLUE)
    ax.set_title("Orders by weekday"); ax.yaxis.set_major_formatter(fmt_k)
    if standalone: save(fig, "12_orders_by_weekday")


def f_status_review(standalone=True):
    g = o[o.review_score.notna()].groupby("delivery_status").review_score.agg(["mean", "count"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(g.index, g["mean"], color=[RED, GREEN, "#999"][:len(g)] if len(g) == 3 else BLUE)
    for i, (m, n) in enumerate(zip(g["mean"], g["count"])): ax.text(i, m + .05, f"{m:.2f}\n(n={n:,})", ha="center", fontsize=12)
    ax.set_ylim(0, 5.2); ax.set_title("Average review by delivery status")
    if standalone: save(fig, "13_review_by_delivery_status")


f_monthly(); f_category(); f_state(); f_reviews(); f_delay_review(); f_delivery_state(); f_repeat(); f_pareto()
f_payment(); f_heatmap(); f_value_dist(); f_weekday(); f_status_review()

# one-page executive summary
fig, ax = plt.subplots(2, 3, figsize=(24, 12))
f_monthly(ax[0, 0], False); f_category(ax[0, 1], False); f_state(ax[0, 2], False)
f_reviews(ax[1, 0], False); f_delay_review(ax[1, 1], False); f_pareto(ax[1, 2], False)
fig.suptitle("Cart2Insights - Executive Summary", fontsize=30, y=1.02)
save(fig, "00_executive_summary")
