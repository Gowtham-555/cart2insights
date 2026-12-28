"""All SQL used by the dashboard (SELECT/WHERE/GROUP BY/HAVING, joins, subqueries, CTEs, window functions).
Every function returns (sql, params). Filters: month range + customer states, applied to order_features (alias o).
Dialect-neutral: works on MySQL 8+ and SQLite 3.25+.
"""

def where(f: dict, extra: str = ""):
    clauses = ["o.purchase_month BETWEEN :m1 AND :m2"]
    params = {"m1": f["m1"], "m2": f["m2"]}
    states = f.get("states") or []
    if states:
        names = []
        for i, s in enumerate(states):
            params[f"st{i}"] = s
            names.append(f":st{i}")
        clauses.append(f"o.customer_state IN ({', '.join(names)})")
    if extra:
        clauses.append(extra)
    return " WHERE " + " AND ".join(clauses), params


def _q(f, sql_template, extra=""):
    w, p = where(f, extra)
    return sql_template.format(w=w), tuple(p.items())


REV = "o.is_revenue_order = 1"

# ---------------- filters ----------------
MONTHS = ("SELECT DISTINCT purchase_month FROM order_features WHERE purchase_month IS NOT NULL ORDER BY 1", ())
STATES = ("SELECT DISTINCT customer_state FROM order_features WHERE customer_state IS NOT NULL ORDER BY 1", ())

# ---------------- 1. Business overview ----------------
def kpis(f):
    return _q(f, """
        SELECT SUM(o.order_value) AS total_revenue, COUNT(DISTINCT o.order_id) AS total_orders,
               COUNT(DISTINCT o.customer_unique_id) AS total_customers, AVG(o.order_value) AS avg_order_value,
               AVG(o.review_score) AS avg_review_score
        FROM order_features o {w}""", REV)

def total_sellers(f):  # join + subquery-free distinct count
    return _q(f, """
        SELECT COUNT(DISTINCT oi.seller_id) AS total_sellers
        FROM order_items oi JOIN order_features o ON o.order_id = oi.order_id {w}""", REV)

# ---------------- 2. Sales ----------------
def monthly_revenue(f):  # CTE + window functions (month-over-month growth, running total)
    return _q(f, """
        WITH monthly AS (
            SELECT o.purchase_month, SUM(o.order_value) AS revenue, COUNT(*) AS orders
            FROM order_features o {w} GROUP BY o.purchase_month)
        SELECT purchase_month, revenue, orders,
               LAG(revenue) OVER (ORDER BY purchase_month) AS prev_revenue,
               ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY purchase_month))
                     / NULLIF(LAG(revenue) OVER (ORDER BY purchase_month), 0), 1) AS mom_growth_pct,
               SUM(revenue) OVER (ORDER BY purchase_month) AS cumulative_revenue
        FROM monthly ORDER BY purchase_month""", REV)

def revenue_by_category(f, n=15):
    return _q(f, f"""
        SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue, COUNT(*) AS items_sold,
               ROUND(100.0 * SUM(oi.price) / SUM(SUM(oi.price)) OVER (), 2) AS revenue_share_pct
        FROM order_items oi
        JOIN order_features o ON o.order_id = oi.order_id
        JOIN products p ON p.product_id = oi.product_id {{w}}
        GROUP BY p.product_category_name_english ORDER BY revenue DESC LIMIT {int(n)}""", REV)

def top_products(f, n=10):
    return _q(f, f"""
        SELECT oi.product_id, p.product_category_name_english AS category, COUNT(*) AS units_sold, SUM(oi.price) AS revenue
        FROM order_items oi
        JOIN order_features o ON o.order_id = oi.order_id
        JOIN products p ON p.product_id = oi.product_id {{w}}
        GROUP BY oi.product_id, p.product_category_name_english ORDER BY units_sold DESC, revenue DESC LIMIT {int(n)}""", REV)

def sales_by_state(f):
    return _q(f, """
        SELECT o.customer_state AS state, COUNT(*) AS orders, SUM(o.order_value) AS revenue, AVG(o.order_value) AS avg_order_value
        FROM order_features o {w} GROUP BY o.customer_state ORDER BY revenue DESC""", REV)

# ---------------- 3. Customers ----------------
_CUST_CTE = """
        WITH cust AS (
            SELECT o.customer_unique_id, o.customer_state, COUNT(DISTINCT o.order_id) AS order_count,
                   SUM(o.order_value) AS total_spending
            FROM order_features o {w} GROUP BY o.customer_unique_id, o.customer_state)"""

def customer_by_state(f):
    return _q(f, """
        SELECT o.customer_state AS state, COUNT(DISTINCT o.customer_unique_id) AS customers
        FROM order_features o {w} GROUP BY o.customer_state ORDER BY customers DESC""", REV)

def customer_spending(f):
    return _q(f, _CUST_CTE + " SELECT customer_unique_id, order_count, total_spending FROM cust", REV)

def repeat_vs_new(f):
    return _q(f, _CUST_CTE + """
        SELECT CASE WHEN order_count > 1 THEN 'Repeat' ELSE 'New (one-time)' END AS customer_type,
               COUNT(*) AS customers, SUM(total_spending) AS revenue, AVG(total_spending) AS avg_spending
        FROM cust GROUP BY CASE WHEN order_count > 1 THEN 'Repeat' ELSE 'New (one-time)' END""", REV)

def top_customers(f, n=10):
    return _q(f, _CUST_CTE + f"""
        SELECT customer_unique_id, customer_state, order_count, total_spending,
               RANK() OVER (ORDER BY total_spending DESC) AS spending_rank
        FROM cust ORDER BY spending_rank LIMIT {int(n)}""", REV)

# ---------------- 4. Sellers & products ----------------
_SELLER_CTE = """
        WITH seller_orders AS (
            SELECT oi.seller_id, o.order_id, SUM(oi.price) AS seller_value, MAX(o.review_score) AS review_score
            FROM order_items oi JOIN order_features o ON o.order_id = oi.order_id {w}
            GROUP BY oi.seller_id, o.order_id)"""

def top_sellers(f, n=10):
    return _q(f, _SELLER_CTE + f"""
        SELECT s.seller_id, s.seller_state, SUM(so.seller_value) AS seller_revenue, COUNT(*) AS seller_order_count,
               AVG(so.review_score) AS avg_review
        FROM seller_orders so JOIN sellers s ON s.seller_id = so.seller_id
        GROUP BY s.seller_id, s.seller_state ORDER BY seller_revenue DESC LIMIT {int(n)}""", REV)

def seller_ratings(f, min_orders=5, n=10):
    return _q(f, _SELLER_CTE + f"""
        SELECT seller_id, COUNT(*) AS orders, AVG(review_score) AS avg_review, SUM(seller_value) AS revenue
        FROM seller_orders GROUP BY seller_id HAVING COUNT(*) >= {int(min_orders)}
        ORDER BY avg_review DESC, orders DESC LIMIT {int(n)}""", REV)

def seller_revenue_distribution(f):
    return _q(f, _SELLER_CTE + """
        SELECT seller_id, SUM(seller_value) AS revenue, COUNT(*) AS orders FROM seller_orders GROUP BY seller_id""", REV)

def category_performance(f, min_items=20):  # subquery in FROM to add the order-level review score
    return _q(f, f"""
        SELECT p.product_category_name_english AS category, COUNT(*) AS items_sold, SUM(oi.price) AS revenue,
               AVG(r.review_score) AS avg_review
        FROM order_items oi
        JOIN products p ON p.product_id = oi.product_id
        JOIN (SELECT o.order_id, o.review_score FROM order_features o {{w}}) r ON r.order_id = oi.order_id
        GROUP BY p.product_category_name_english HAVING COUNT(*) >= {int(min_items)}
        ORDER BY revenue DESC""", REV)

# ---------------- 5. Delivery ----------------
def delivery_summary(f):
    return _q(f, """
        SELECT AVG(o.delivery_days) AS avg_delivery_days, AVG(o.estimated_days) AS avg_estimated_days,
               AVG(CASE WHEN o.delivery_status = 'Delayed' THEN 1.0 ELSE 0.0 END) AS delayed_rate
        FROM order_features o {w}""", "o.delivery_status IN ('On Time', 'Delayed')")

def on_time_vs_delayed(f):
    return _q(f, """
        SELECT o.delivery_status, COUNT(*) AS orders, AVG(o.review_score) AS avg_review
        FROM order_features o {w} GROUP BY o.delivery_status""", "o.delivery_status IN ('On Time', 'Delayed')")

def delivery_by_state(f):
    return _q(f, """
        SELECT o.customer_state AS state, COUNT(*) AS orders, AVG(o.delivery_days) AS avg_delivery_days,
               AVG(CASE WHEN o.delivery_status = 'Delayed' THEN 1.0 ELSE 0.0 END) AS delayed_rate
        FROM order_features o {w} GROUP BY o.customer_state HAVING COUNT(*) >= 10 ORDER BY avg_delivery_days DESC""",
              "o.delivery_status IN ('On Time', 'Delayed')")

def delay_vs_review(f):
    return _q(f, """
        SELECT CASE WHEN o.delivery_delay_days <= -7 THEN '1) 7+ days early'
                    WHEN o.delivery_delay_days <= 0 THEN '2) 0-7 days early'
                    WHEN o.delivery_delay_days <= 3 THEN '3) 1-3 days late'
                    WHEN o.delivery_delay_days <= 7 THEN '4) 4-7 days late'
                    ELSE '5) 8+ days late' END AS delay_bucket,
               COUNT(*) AS orders, AVG(o.review_score) AS avg_review
        FROM order_features o {w} GROUP BY 1 ORDER BY 1""",
              "o.delivery_status IN ('On Time', 'Delayed') AND o.review_score IS NOT NULL")

# ---------------- 6. Customer experience ----------------
def review_distribution(f):
    return _q(f, """
        SELECT ROUND(o.review_score) AS score, COUNT(*) AS orders,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
        FROM order_features o {w} GROUP BY ROUND(o.review_score) ORDER BY score""", "o.review_score IS NOT NULL")

def reviews_by_category(f, min_orders=30):
    return _q(f, f"""
        SELECT o.primary_category AS category, COUNT(*) AS orders, AVG(o.review_score) AS avg_review
        FROM order_features o {{w}} GROUP BY o.primary_category HAVING COUNT(*) >= {int(min_orders)}
        ORDER BY avg_review""", "o.review_score IS NOT NULL AND o.primary_category IS NOT NULL")

def rating_vs_delivery(f):
    return _q(f, """
        SELECT ROUND(o.review_score) AS score, AVG(o.delivery_days) AS avg_delivery_days, COUNT(*) AS orders
        FROM order_features o {w} GROUP BY ROUND(o.review_score) ORDER BY score""",
              "o.review_score IS NOT NULL AND o.delivery_days IS NOT NULL")
