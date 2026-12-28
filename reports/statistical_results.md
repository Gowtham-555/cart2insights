# Statistical Analysis Results

Significance level: alpha = 0.05. Each test reports hypothesis, assumptions, p-value, effect size, decision and business meaning.

---

## 1. Independent two-sample t-test: delivery status and review score

- **H0:** Delayed and on-time orders have the same mean review score.
- **H1:** Delayed orders have a lower mean review score.
- **Method:** Welch t-test (one-sided), on delivered orders with a review.

| Group | Orders | Mean review |
|---|---|---|
| Delayed | 6,381 | 2.27 |
| On-time | 89,443 | 4.29 |

- **Assumptions:** Levene p is about 1e-292, so variances differ and Welch's version is used. Review score is ordinal, but the sample is very large. A Mann-Whitney test gave the same result (p < 0.001).
- **Result:** t = -100.74, p < 0.001.
- **Effect size:** Cohen's d = -1.47 (very large).
- **Decision:** Reject H0.
- **Business insight:** Late delivery is associated with review scores about two points lower. Reducing delays is the most direct way to improve satisfaction. This is an association, not proof of cause.

---

## 2. One-way ANOVA: product category and order value

- **H0:** Mean order value is equal across the top 10 categories.
- **H1:** At least one category differs.
- **Method:** One-way ANOVA on log(order value). Each order's category is the category of its highest-priced item.
- **Assumptions:** Levene p is about 1e-217 (unequal variances). Groups are large (3,788 to 9,184 orders), and a Kruskal-Wallis test agreed (p < 0.001).
- **Result:** F = 480.3, p < 0.001.
- **Effect size:** eta squared = 0.066 (medium).
- **Decision:** Reject H0.

| Category | Orders | Mean | Median |
|---|---|---|---|
| telephony | 4,073 | 92.9 | 45.2 |
| housewares | 5,680 | 133.4 | 88.1 |
| bed_bath_table | 9,184 | 133.5 | 105.6 |
| furniture_decor | 6,188 | 141.7 | 104.6 |
| toys | 3,788 | 144.7 | 104.3 |
| sports_leisure | 7,493 | 149.2 | 110.9 |
| computers_accessories | 6,512 | 158.6 | 103.2 |
| health_beauty | 8,613 | 164.0 | 104.1 |
| auto | 3,793 | 176.6 | 111.4 |
| watches_gifts | 5,478 | 231.0 | 158.5 |

- **Business insight:** Spending differs meaningfully by category. `watches_gifts` suits premium bundles, and `telephony` suits accessory add-ons. ANOVA shows that groups differ but not which pairs. A post-hoc test (Tukey) would show that.

---

## 3. Chi-square test of independence: payment method and order status

- **H0:** Payment method and order status are independent.
- **H1:** They are associated.
- **Method:** Chi-square on the first payment of each order. Rare statuses (created, approved, invoiced, processing) were grouped as "other".
- **Assumption:** The minimum expected cell count is 9.0, which is above 5, so the test is valid.
- **Result:** chi2 = 461.6, dof = 12, p is about 3e-91.
- **Effect size:** Cramér's V = 0.039 (very weak).
- **Decision:** Reject H0.

| Payment | Orders | Delivered | Canceled |
|---|---|---|---|
| boleto | 19,783 | 97.0% | 0.5% |
| credit_card | 76,476 | 97.1% | 0.6% |
| debit_card | 1,477 | 97.2% | 0.5% |
| voucher | 1,621 | 92.4% | 4.7% |

- **Business insight:** The association is statistically significant because the sample is huge, but it is practically weak and comes almost entirely from voucher orders. Boleto and card payments behave alike. Voucher cancellations deserve a closer look.

---

## Summary

| Test | Statistically significant | Practical importance |
|---|---|---|
| Delay vs review score | Yes | Very large (d = -1.47) |
| Category vs order value | Yes | Medium (eta squared = 0.066) |
| Payment vs order status | Yes | Very weak (V = 0.039) |

With very large samples almost any difference is "significant", so effect size matters more than the p-value when deciding what to act on.
