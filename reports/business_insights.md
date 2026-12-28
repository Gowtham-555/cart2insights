# Business Insights

Every finding follows **Observation → Interpretation → Business Impact**.

> **Definitions used in this report**
> - Revenue in SQL queries = item price of *delivered* orders (13.22M). The dashboard shows price + freight (about 15.4M).
> - "Delayed" in the t-test and dashboard = delivered at least one full day after the estimated date. SQL exploration compares exact timestamps, so counts differ slightly.
> - Data before January 2017 has very few orders, so 2016 growth rates are not meaningful.

---

## 1. Revenue is concentrated in three states
- **Observation:** São Paulo (SP) alone has 40,501 orders and 5.07M revenue, about 38% of the total. SP, RJ and MG together contribute about 63%.
- **Interpretation:** The business depends heavily on the south-east region. Other states have low penetration.
- **Business Impact:** A problem in these three states would hit revenue hard. Targeted marketing and better delivery in other states offers growth.

## 2. Revenue grew strongly through 2017, then flattened
- **Observation:** Monthly revenue rose steadily through 2017, peaked in November 2017 (around 1.15M, the Black Friday period) and stayed near 1M through 2018.
- **Interpretation:** The platform reached a growth phase in 2017, then plateaued.
- **Business Impact:** Seasonal campaigns work. Keeping 2018 growth going needs new demand drivers beyond acquisition.

## 3. 97% of customers buy only once
- **Observation:** 90,557 customers (97.0%) are one-time buyers, generating 94.5% of revenue. 2,801 repeat customers (3.0%) generate 5.5%. A repeat customer spends about 260 on average versus about 138 for a one-time customer.
- **Interpretation:** The platform acquires customers but does not bring them back. Retention is weak.
- **Business Impact:** Even a small rise in repeat rate lifts revenue. Follow-up emails, loyalty offers and post-purchase discounts are the first levers.

## 4. Top spenders are one-off big purchases
- **Observation:** The top customer spent 13,440 in a single order, and the second spent 7,388 over 2 orders. The average order value is about 137 (item price only).
- **Interpretation:** The highest-value customers are mostly big one-time buyers, not loyal regulars.
- **Business Impact:** High-value buyers are a good target for re-engagement offers.

## 5. Seller revenue is highly skewed
- **Observation:** Across 2,970 sellers, mean revenue is 4,452 but the median is only 846. The top seller earns about 227K, and 75% of sellers earn under 3,498.
- **Interpretation:** A few large sellers carry most of the revenue. Most sellers are small.
- **Business Impact:** Retain the top sellers and build support (promotion, logistics) to grow mid-sized sellers.

## 6. Delivery delay sharply lowers customer satisfaction
- **Observation:** Delayed orders average a review score of 2.27, against 4.29 for on-time orders (full-day definition). With exact timestamps the gap is 2.57 versus 4.29. Delayed orders are about 7 to 8% of deliveries.
- **Interpretation:** Delay is strongly associated with bad reviews (Cohen's d = -1.47, a very large effect). This shows association, not proven causation.
- **Business Impact:** Reducing late deliveries is the most direct way to raise ratings and repeat purchases.

## 7. Remote states wait longest, but late-rate differs from wait time
- **Observation:** RR, AP, AM, PA and MA take 21 to 29 days on average. AL has the highest late rate (23.9%) with 24.5 days, MA is at 19.7%. RR, AP and AM wait long but have low late rates (4 to 12%).
- **Interpretation:** Distance drives delivery time, while lateness depends on how realistic the estimate is. Remote states seem to get longer estimates, AL and MA do not.
- **Business Impact:** Set realistic estimates in AL and MA and review carriers there. States with few orders (RR, AP) have small samples, so treat their percentages with caution.

## 8. Average order value differs by category
- **Observation:** Orders led by `watches_gifts` average 231 (median 158.5), while `telephony` averages 92.9 (median 45.2).
- **Interpretation:** Category explains a medium share of order-value variation (eta squared = 0.066). Product price, quantity and shipping explain the rest.
- **Business Impact:** Offer premium bundles in `watches_gifts`, and accessory add-ons in `telephony` to lift basket size.

## 9. Payment method barely affects order outcome, except vouchers
- **Observation:** Boleto, credit card and debit card orders are about 97% delivered. Voucher orders are 92.4% delivered and 4.7% canceled, about 8 to 9 times the cancel rate of the others.
- **Interpretation:** The statistical association (Cramér's V = 0.039) comes almost entirely from vouchers. The data does not say why.
- **Business Impact:** No change needed for boleto or cards. Investigate voucher cancellations separately.

## 10. Customer experience is mostly good, but unhappy customers are very unhappy
- **Observation:** About 58% of reviews are 5 stars. One-star reviews (about 11,500) far outnumber two-star reviews (about 3,000). Most deliveries finish in 5 to 15 days, with a long tail past 30 days.
- **Interpretation:** Satisfied customers are the majority, but a dissatisfied customer tends to give the lowest score straight away. The long delivery tail is consistent with this (see Insight 6).
- **Business Impact:** Cutting the number of very slow deliveries (30+ days) is the clearest way to reduce one-star reviews.

## 11. Delivery time is the factor most linked to ratings
- **Observation:** Median delivery time rises as the review score falls: about 9 days for 5-star orders against about 16 days for 1-star orders. In the correlation matrix, review score is related to delivery days (-0.33) and delivery delay (-0.27), but hardly to order value (-0.04) or freight (-0.09).
- **Interpretation:** Satisfaction depends more on how long customers wait than on how much they spend. A correlation of -0.33 is moderate, so delivery is not the only driver. Product quality and wrong items are not measured here. Not every one-star order was late.
- **Business Impact:** Improving delivery speed is likely to raise ratings more than price changes would.

---

## Data quality notes
- Geolocation had 261,831 duplicate rows. It was reduced to one row per zip prefix (mean coordinates, most common city and state).
- 547 orders have more than one review. All reviews are stored. The latest review per order is used for order-level analysis.
- 8 orders are marked delivered but have no delivery date. They are kept and excluded only from delivery analysis.
- 9 payments with value 0 or type `not_defined` were removed.
- 610 products had no category and were labelled `unknown`.
- Price and freight outliers were kept because they reflect real high-value items and long-distance shipping.