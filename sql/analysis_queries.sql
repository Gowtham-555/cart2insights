-- Cart2Insights: SQL business analysis
USE cart2insights;

-- 1. Business KPIs (aggregation, JOIN)
SELECT ROUND(SUM(i.price), 2) AS total_revenue,
       COUNT(DISTINCT o.order_id) AS total_orders,
       COUNT(DISTINCT c.customer_unique_id) AS total_customers,
       COUNT(DISTINCT i.seller_id) AS total_sellers,
       ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o
JOIN order_items i ON o.order_id = i.order_id
JOIN customers c   ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered';

-- 2. Average review score
SELECT ROUND(AVG(review_score), 2) AS avg_review_score
FROM order_reviews
WHERE is_latest_review = 1;

-- 3. Monthly revenue trend (GROUP BY, ORDER BY)
SELECT CONCAT(YEAR(o.order_purchase_timestamp), '-', LPAD(MONTH(o.order_purchase_timestamp), 2, '0')) AS month,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(i.price), 2) AS revenue
FROM orders o
JOIN order_items i ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY month
ORDER BY month;

-- 4. Top 10 categories by revenue (JOIN, LIMIT)
SELECT p.product_category_name_english AS category,
       COUNT(*) AS items_sold,
       ROUND(SUM(i.price), 2) AS revenue
FROM order_items i
JOIN products p ON i.product_id = p.product_id
JOIN orders o   ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY category
ORDER BY revenue DESC
LIMIT 10;

-- 5. Categories with more than 500 orders (HAVING)
SELECT p.product_category_name_english AS category,
       COUNT(DISTINCT i.order_id) AS orders,
       ROUND(AVG(i.price), 2) AS avg_price
FROM order_items i
JOIN products p ON i.product_id = p.product_id
GROUP BY category
HAVING orders > 500
ORDER BY avg_price DESC;

-- 6. Sales by state
SELECT c.customer_state AS state,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(i.price), 2) AS revenue
FROM orders o
JOIN customers c   ON o.customer_id = c.customer_id
JOIN order_items i ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY state
ORDER BY revenue DESC;

-- 7. Sellers above average revenue (SUBQUERY)
SELECT seller_id, ROUND(SUM(price), 2) AS revenue
FROM order_items
GROUP BY seller_id
HAVING SUM(price) > (
    SELECT AVG(seller_total) FROM (
        SELECT SUM(price) AS seller_total FROM order_items GROUP BY seller_id
    ) t
)
ORDER BY revenue DESC
LIMIT 15;

-- 8. Top 10 customers (CTE)
WITH customer_spend AS (
    SELECT c.customer_unique_id,
           COUNT(DISTINCT o.order_id) AS orders,
           SUM(i.price) AS spend
    FROM orders o
    JOIN customers c   ON o.customer_id = c.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT customer_unique_id, orders, ROUND(spend, 2) AS total_spend
FROM customer_spend
ORDER BY spend DESC
LIMIT 10;

-- 9. Repeat vs one-time customers (CTE)
WITH cust AS (
    SELECT c.customer_unique_id,
           COUNT(DISTINCT o.order_id) AS orders,
           SUM(i.price) AS spend
    FROM orders o
    JOIN customers c   ON o.customer_id = c.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN orders > 1 THEN 'Repeat' ELSE 'One-time' END AS customer_type,
       COUNT(*) AS customers,
       ROUND(SUM(spend), 2) AS revenue
FROM cust
GROUP BY customer_type;

-- 10. Top 3 sellers per state (WINDOW: RANK)
WITH seller_rev AS (
    SELECT s.seller_id, s.seller_state, SUM(i.price) AS revenue
    FROM order_items i
    JOIN sellers s ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_state
)
SELECT *
FROM (
    SELECT seller_state, seller_id, ROUND(revenue, 2) AS revenue,
           RANK() OVER (PARTITION BY seller_state ORDER BY revenue DESC) AS state_rank
    FROM seller_rev
) r
WHERE state_rank <= 3
ORDER BY seller_state, state_rank;

-- 11. Month-over-month growth (WINDOW: LAG)
WITH monthly AS (
    SELECT CONCAT(YEAR(o.order_purchase_timestamp), '-', LPAD(MONTH(o.order_purchase_timestamp), 2, '0')) AS month,
           SUM(i.price) AS revenue
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY month
)
SELECT month, ROUND(revenue, 2) AS revenue,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month) * 100, 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- 12. Delayed vs on-time review score
SELECT CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
            THEN 'Delayed' ELSE 'On-time' END AS delivery_status,
       COUNT(*) AS orders,
       ROUND(AVG(r.review_score), 2) AS avg_review_score
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id AND r.is_latest_review = 1
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY delivery_status;

-- 13. Delivery performance by state
SELECT c.customer_state AS state,
       COUNT(*) AS delivered_orders,
       ROUND(AVG(DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp)), 1) AS avg_delivery_days,
       ROUND(AVG(o.order_delivered_customer_date > o.order_estimated_delivery_date) * 100, 1) AS pct_delayed
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY state
ORDER BY avg_delivery_days DESC;

-- 14. Payment type vs order status
SELECT p.payment_type, o.order_status, COUNT(DISTINCT o.order_id) AS orders
FROM orders o
JOIN order_payments p ON o.order_id = p.order_id
GROUP BY p.payment_type, o.order_status
ORDER BY p.payment_type, orders DESC;

