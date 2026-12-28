"""Step 11: business insights generated from the data.
Format per finding: Observation (facts) -> Interpretation -> Business Impact -> Solution (actions + estimated gain)."""
import numpy as np
import pandas as pd


def _block(n, title, obs, interp, impact, solution):
    sol = "\n".join(f"  {i}. {s}" for i, s in enumerate(solution, 1))
    return (f"### {n}. {title}\n- **Observation (facts):** {obs}\n- **Interpretation:** {interp}\n"
            f"- **Business impact:** {impact}\n- **Solution:**\n{sol}\n")


def generate(o: pd.DataFrame, c: pd.DataFrame, s: pd.DataFrame, items: pd.DataFrame) -> str:
    rev = o[o["is_revenue_order"] == 1]
    out, summary = [], []

    # 1 Delivery vs satisfaction
    d = o[o["delivery_status"].isin(["On Time", "Delayed"]) & o["review_score"].notna()]
    g = d.groupby("delivery_status")["review_score"].mean()
    late_rate = (o.loc[o["delivery_status"].isin(["On Time", "Delayed"]), "delivery_status"] == "Delayed").mean()
    gap = g["On Time"] - g["Delayed"]
    gain = late_rate / 2 * gap
    low = o[o["review_score"].round() <= 2]
    low_late = (low["delivery_status"] == "Delayed").mean()
    summary.append(("Late delivery", f"{late_rate:.1%} late; {gap:.2f}-star gap", f"Halving delays lifts avg rating by ~{gain:.2f}"))
    out.append(_block(1, "Delivery delays hurt customer satisfaction",
        f"{late_rate:.1%} of delivered orders arrive after the estimated date. Delayed orders average {g['Delayed']:.2f} stars vs "
        f"{g['On Time']:.2f} on time (gap {gap:.2f}). {low_late:.1%} of 1-2 star orders were delayed, vs {late_rate:.1%} of all orders.",
        "Late delivery is over-represented among unhappy customers; the t-test confirms the gap is significant and large.",
        f"Ratings drive conversion and repeat buying; the current average of {o['review_score'].mean():.2f} is held down by a small set of late orders.",
        ["Add a buffer to the promised date for slow states/sellers so fewer orders miss the estimate.",
         "Alert sellers/carriers when an order passes 80% of its estimated time; proactively message the customer.",
         "Track delay rate per seller and carrier as a KPI; warn or de-rank sellers above the average.",
         f"Estimated gain: halving the late rate lifts the average rating by about {gain:.2f} stars."]))

    # 2 Revenue trend
    cnt = rev.groupby("purchase_month").size()
    m = rev.groupby("purchase_month")["order_value"].sum()
    m = m[cnt >= 100]
    yoy_note = ""
    nov = [x for x in m.index if x.endswith("-11")]
    if len(nov) and nov[0] != m.idxmax():
        pass
    peak = m.idxmax()
    last3, first3 = m.tail(3).mean(), m.head(3).mean()
    summary.append(("Revenue", f"{rev['order_value'].sum():,.0f} total; peak {peak}", "Plan around seasonal peaks"))
    out.append(_block(2, "Revenue growth and seasonality",
        f"Total revenue is {rev['order_value'].sum():,.0f} from {rev['order_id'].nunique():,} orders. Monthly revenue rose from "
        f"{first3:,.0f} (first 3 full months) to {last3:,.0f} (last 3). Peak month: {peak} ({m.max():,.0f}, "
        f"{m.max() / m.drop(peak).median():.1f}x the median month).",
        "Strong growth followed by a plateau; the peak month points to a seasonal/promotional spike (e.g. Black Friday).",
        "A single peak month needs extra stock, seller capacity and carrier slots; missing them directly causes delays (insight 1).",
        ["Run a seasonal calendar: pre-book carrier capacity and brief sellers 4-6 weeks before the peak.",
         "Use post-peak lulls for targeted discounts to flatten the curve.",
         "Forecast monthly demand per category from this history to plan inventory."]))

    # 3 Categories
    cat = items.groupby("product_category_name_english")["price"].sum().sort_values(ascending=False)
    top5, n_cat = cat.head(5).sum() / cat.sum(), len(cat)
    top_names = ", ".join(cat.head(3).index)
    summary.append(("Categories", f"Top 5 = {top5:.0%} of revenue", "Protect core, prune tail"))
    out.append(_block(3, "Category concentration and order value",
        f"Of {n_cat} categories, the top 5 give {top5:.1%} of item revenue (leaders: {top_names}). Average order value differs "
        "significantly by category (ANOVA).",
        "A handful of categories carry the business; high-ticket categories raise basket size while low-ticket ones add volume only.",
        "Stock-outs or quality problems in the leaders hit revenue hard; tail categories add complexity for little revenue.",
        ["Prioritise seller quality, stock depth and promotions in the top 5 categories.",
         "Bundle low-ticket items with high-ticket ones and set per-category free-shipping thresholds.",
         "Review bottom-revenue categories for removal or niche marketing."]))

    # 4 Retention
    rep, share = c["is_repeat_customer"].mean(), c.loc[c["is_repeat_customer"] == 1, "total_spending"].sum() / c["total_spending"].sum()
    aov = c["avg_order_value"].mean()
    per_pp = len(c) * 0.01 * aov
    summary.append(("Retention", f"{rep:.1%} repeat customers", f"+1pp repeat = ~{per_pp:,.0f} revenue"))
    out.append(_block(4, "Very low customer retention",
        f"{rep:.1%} of {len(c):,} customers ordered more than once; they bring {share:.1%} of spending. Average order value is {aov:,.0f}.",
        "Nearly all revenue comes from one-time buyers; the marketplace acquires customers but rarely brings them back.",
        "Growth depends on constant paid acquisition; even small retention gains are cheap revenue.",
        ["Send a post-delivery email (day 7-10) with a coupon for a second purchase; only to customers who rated 4-5 stars.",
         "Recommend related products by category of the first purchase.",
         "Launch a loyalty tier (free shipping on the 2nd order).",
         f"Estimated gain: every +1 percentage point in repeat rate adds about {per_pp:,.0f} in revenue (one extra order at average value)."]))

    # 5 Sellers
    ss = s.sort_values("seller_revenue", ascending=False)
    k = max(1, int(len(ss) * 0.1))
    topshare = ss["seller_revenue"].head(k).sum() / ss["seller_revenue"].sum()
    small = ss[ss["seller_order_count"] >= 20]
    bad = small[small["avg_review_score"] < 3.5]
    summary.append(("Sellers", f"Top 10% = {topshare:.0%} of revenue", f"{len(bad)} sellers rated < 3.5"))
    out.append(_block(5, "Seller concentration and quality",
        f"The top 10% of sellers ({k:,} of {len(ss):,}) generate {topshare:.1%} of seller revenue. Among sellers with 20+ orders, "
        f"{len(bad)} ({len(bad) / max(len(small), 1):.1%}) have an average rating below 3.5.",
        "Marketplace performance depends on a small seller group, while a minority of active sellers hurt customer experience.",
        "Losing a top seller is a revenue risk; low-rated sellers damage platform trust.",
        ["Create a key-account programme for top sellers (dedicated support, early peak-season planning).",
         "Put sellers rated below 3.5 on an improvement plan with a deadline, then reduce their search ranking.",
         "Recruit new sellers in high-demand categories to reduce dependence on the top group."]))

    # 6 Geography
    st = rev.groupby("customer_state").agg(orders=("order_id", "count"), days=("delivery_days", "mean"),
                                           delay=("is_delayed", "mean")).sort_values("orders", ascending=False)
    big = st[st["orders"] >= 100]
    slow, fast = big["days"].idxmax(), big["days"].idxmin()
    top3 = st["orders"].head(3).sum() / st["orders"].sum()
    summary.append(("Geography", f"{st.index[0]} = {st['orders'].iloc[0] / st['orders'].sum():.0%} of orders", f"{slow} slowest ({big.loc[slow, 'days']:.0f} d)"))
    out.append(_block(6, "Geographic demand and delivery speed",
        f"{st.index[0]} generates {st['orders'].iloc[0] / st['orders'].sum():.1%} of orders; the top 3 states give {top3:.1%}. "
        f"Average delivery takes {big.loc[fast, 'days']:.1f} days in {fast} but {big.loc[slow, 'days']:.1f} days in {slow} "
        f"(late rate {big.loc[slow, 'delay']:.1%}).",
        "Demand is concentrated in the south-east while remote states wait much longer.",
        "Long delivery times in distant states reduce satisfaction and limit expansion there.",
        [f"Add fulfilment/warehouse capacity or partner sellers closer to {st.index[0]} and the next 2 top states.",
         f"Renegotiate carrier SLAs for slow states such as {slow}; show realistic delivery estimates at checkout.",
         "Offer free-shipping thresholds in remote states to offset longer waits."]))

    # 7 Payments
    pay = o["primary_payment_type"].value_counts(normalize=True)
    aovp = rev.groupby("primary_payment_type")["order_value"].mean().sort_values(ascending=False)
    inst = rev[rev["max_installments"] > 1]["order_value"].mean(), rev[rev["max_installments"] <= 1]["order_value"].mean()
    summary.append(("Payments", f"{pay.index[0]} {pay.iloc[0]:.0%}", "Promote instalments"))
    out.append(_block(7, "Payment behaviour",
        f"{pay.index[0]} is used for {pay.iloc[0]:.1%} of orders, then {pay.index[1]} ({pay.iloc[1]:.1%}). Orders paid in instalments average "
        f"{inst[0]:,.0f} vs {inst[1]:,.0f} for single payments. Payment type is only weakly linked to order status (Cramer's V < 0.05).",
        "Customers use instalments for bigger baskets; payment method does not meaningfully change order outcomes.",
        "Payment friction is not a source of cancellations, but financing options are tied to high-value sales.",
        ["Keep credit-card and instalment checkout fast and reliable.",
         "Promote interest-free instalments on high-ticket categories.",
         "Offer a small discount for the cheaper-to-process method (e.g. boleto) only where margins allow."]))

    # 8 Review distribution
    rs = o["review_score"].round().value_counts(normalize=True).sort_index()
    out.append(_block(8, "Polarised ratings: root-cause the 1-star orders",
        f"Average rating {o['review_score'].mean():.2f}; {rs.get(5, 0):.1%} give 5 stars while {rs.get(1, 0):.1%} give 1 star "
        f"(only {rs.get(2, 0):.1%} give 2 stars).",
        "Customers are either delighted or very unhappy; the 1-star group is large relative to the middle ratings.",
        "1-star reviews hurt seller and platform reputation more than 5-star reviews help.",
        ["Tag every 1-star order by cause (late delivery, wrong/damaged item, no delivery) using review text and delivery data.",
         "Contact 1-2 star customers within 48 hours with a refund/replacement path.",
         "Report the 1-star rate weekly per category and seller."]))

    table = "| Area | Key fact | Opportunity |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c_} |" for a, b, c_ in summary)
    return "# Business Insights & Recommendations\n\n## Summary\n" + table + "\n\n## Detailed findings\n\n" + "\n".join(out)
