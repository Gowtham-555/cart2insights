# ER Diagram (renders on GitHub)

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|{ ORDER_PAYMENTS : "paid by"
    ORDERS ||--o{ ORDER_REVIEWS : receives
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    SELLERS ||--o{ ORDER_ITEMS : fulfils
    CATEGORY_TRANSLATION ||--o{ PRODUCTS : translates
    GEOLOCATION ||--o{ CUSTOMERS : "zip prefix (soft link)"
    GEOLOCATION ||--o{ SELLERS : "zip prefix (soft link)"
    CUSTOMERS { string customer_id PK
        string customer_unique_id
        int customer_zip_code_prefix
        string customer_city
        string customer_state }
    ORDERS { string order_id PK
        string customer_id FK
        string order_status
        datetime order_purchase_timestamp
        datetime order_delivered_customer_date
        datetime order_estimated_delivery_date }
    ORDER_ITEMS { string order_id PK,FK
        int order_item_id PK
        string product_id FK
        string seller_id FK
        float price
        float freight_value }
    ORDER_PAYMENTS { string order_id PK,FK
        int payment_sequential PK
        string payment_type
        int payment_installments
        float payment_value }
    ORDER_REVIEWS { string review_id PK
        string order_id PK,FK
        int review_score
        datetime review_creation_date }
    PRODUCTS { string product_id PK
        string product_category_name
        float product_weight_g }
    SELLERS { string seller_id PK
        int seller_zip_code_prefix
        string seller_state }
    CATEGORY_TRANSLATION { string product_category_name PK
        string product_category_name_english }
    GEOLOCATION { int geolocation_zip_code_prefix PK
        float geolocation_lat
        float geolocation_lng }
```
Zip-prefix and product-category links are "soft" (not enforced FKs) because some prefixes/categories have no match.
