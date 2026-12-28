# DATA DICTIONARY

## 1. Customers Dataset

File: olist_customers_dataset.csv

Purpose:
Contains customer information and location details.

Columns:
- customer_id
- customer_unique_id
- customer_zip_code_prefix
- customer_city
- customer_state

Primary Key:
customer_id

Relationship:
customer_id connects with customer_id in the Orders table.# Data Dictionary
| Table | Key columns | Description |
|---|---|---|
| customers | PK customer_id; customer_unique_id | One row per order-customer id; `customer_unique_id` identifies the real person (used for repeat-customer logic) |
| geolocation | PK zip prefix (after aggregation) | Mean lat/lng, modal city/state per zip prefix |
| orders | PK order_id, FK customer_id | Status and purchase / approval / carrier / delivery / estimated-delivery timestamps |
| order_items | PK (order_id, order_item_id), FK product_id, seller_id | Items per order: price, freight_value, shipping_limit_date |
| order_payments | PK (order_id, payment_sequential), FK order_id | payment_type, installments, payment_value |
| order_reviews | PK (review_id, order_id), FK order_id | review_score 1-5, comment title/message, dates |
| products | PK product_id | Category, name/description length, photos, weight, dimensions (`lenght` renamed `length`) |
| sellers | PK seller_id | Seller zip prefix, city, state |
| category_translation | PK product_category_name | Portuguese -> English category names |

## Engineered features (tables `order_features`, `customer_features`, `seller_features`)
- **order_value** = items price + freight; **delivery_days** = delivered - purchase; **delivery_delay_days** = delivered - estimated (positive = late); **delivery_status** = On Time / Delayed / Not Delivered; **is_revenue_order** excludes canceled/unavailable.
- **customer**: order_count, total_spending, avg_order_value, is_repeat_customer (by `customer_unique_id`).
- **seller**: seller_revenue, seller_order_count, items_sold, avg_review_score, avg_delivery_days, delay_rate.
