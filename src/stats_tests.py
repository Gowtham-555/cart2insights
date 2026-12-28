"""Step 9: hypothesis tests. Flow: hypothesis -> test -> assumptions -> p-value -> decision -> business insight."""
import numpy as np
import pandas as pd
from scipy import stats

ALPHA = 0.05


def _decision(p):
    return "Reject H0" if p < ALPHA else "Fail to reject H0"


def _shapiro(x, n=5000, seed=42):
    x = pd.Series(x).dropna()
    x = x.sample(min(n, len(x)), random_state=seed)
    return stats.shapiro(x).pvalue


def ttest_delivery_vs_review(o: pd.DataFrame) -> dict:
    d = o[(o["delivery_status"].isin(["Delayed", "On Time"])) & o["review_score"].notna()]
    late = d.loc[d["delivery_status"] == "Delayed", "review_score"]
    ontime = d.loc[d["delivery_status"] == "On Time", "review_score"]
    lev_p = stats.levene(late, ontime).pvalue
    equal_var = lev_p >= ALPHA
    t, p = stats.ttest_ind(late, ontime, equal_var=equal_var, alternative="less")
    sp = np.sqrt(((len(late) - 1) * late.var() + (len(ontime) - 1) * ontime.var()) / (len(late) + len(ontime) - 2))
    cohen_d = (late.mean() - ontime.mean()) / sp
    mw_p = stats.mannwhitneyu(late, ontime, alternative="less").pvalue
    sig = p < ALPHA
    return {
        "title": "T-Test: Delivery status vs Review score",
        "H0": "Mean review score of delayed orders >= mean review score of on-time orders",
        "H1": "Mean review score of delayed orders < mean review score of on-time orders (one-tailed)",
        "test": f"Independent two-sample t-test ({'Student' if equal_var else 'Welch'}), one-tailed",
        "assumptions": [
            "Independent groups: each order belongs to exactly one group - OK",
            f"Normality: Shapiro-Wilk p (delayed)={_shapiro(late):.4g}, (on-time)={_shapiro(ontime):.4g}; scores are ordinal 1-5, "
            f"so exact normality fails, but n={len(late):,}/{len(ontime):,} is large (CLT). Confirmed with Mann-Whitney U (p={mw_p:.4g})",
            f"Equal variance: Levene p={lev_p:.4g} -> {'equal variances' if equal_var else 'unequal, so Welch correction used'}"],
        "stat": f"t = {t:.3f}", "p_value": p, "decision": _decision(p),
        "effect_size": f"Cohen's d = {cohen_d:.3f}",
        "summary": {"mean_delayed": late.mean(), "mean_on_time": ontime.mean(), "n_delayed": len(late), "n_on_time": len(ontime)},
        "insight": (f"Delayed orders average {late.mean():.2f} stars vs {ontime.mean():.2f} for on-time orders "
                    f"(difference {late.mean() - ontime.mean():+.2f}). "
                    + ("The drop is statistically significant, so delivery delays hurt satisfaction; improving on-time "
                       "delivery is a direct lever for review scores." if sig else
                       "No significant drop was found, so delays do not appear to be a main driver of satisfaction.")),
    }


def anova_category_vs_value(o: pd.DataFrame, min_n=30) -> dict:
    d = o[(o["is_revenue_order"] == 1) & o["primary_category"].notna() & (o["order_value"] > 0)]
    counts = d["primary_category"].value_counts()
    d = d[d["primary_category"].isin(counts[counts >= min_n].index)].copy()
    d["log_value"] = np.log1p(d["order_value"])
    groups = [g["log_value"].values for _, g in d.groupby("primary_category")]
    lev_p = stats.levene(*groups).pvalue
    f, p = stats.f_oneway(*groups)
    h, kw_p = stats.kruskal(*groups)
    grand = d["log_value"].mean()
    ssb = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    eta2 = ssb / ((d["log_value"] - grand) ** 2).sum()
    means = d.groupby("primary_category")["order_value"].mean().sort_values(ascending=False)
    sig = p < ALPHA
    return {
        "title": "One-Way ANOVA: Product category vs Order value",
        "H0": "Mean order value is the same across all product categories",
        "H1": "At least one category has a different mean order value",
        "test": f"One-way ANOVA on log(1+order value), {len(groups)} categories with n >= {min_n}",
        "assumptions": [
            "Independence: one observation per order - OK",
            "Normality: raw order value is right-skewed, so log transform applied; ANOVA is robust with large groups",
            f"Homogeneity of variance: Levene p={lev_p:.4g} -> {'OK' if lev_p >= ALPHA else 'violated; interpret with the Kruskal-Wallis check'}",
            f"Non-parametric check: Kruskal-Wallis p={kw_p:.4g}"],
        "stat": f"F = {f:.3f}", "p_value": p, "decision": _decision(p),
        "effect_size": f"eta-squared = {eta2:.3f}",
        "summary": {"highest": means.head(3).round(2).to_dict(), "lowest": means.tail(3).round(2).to_dict()},
        "insight": ((f"Average order value differs significantly by category (highest: {means.index[0]} at {means.iloc[0]:,.0f}; "
                     f"lowest: {means.index[-1]} at {means.iloc[-1]:,.0f}). Category explains about {eta2:.0%} of the variance. "
                     "Promotion, bundling and free-shipping thresholds should be set per category.") if sig else
                    "Order value does not differ significantly across categories, so one spend-based strategy fits all."),
    }


def chi_square_payment_vs_status(o: pd.DataFrame, min_expected=5) -> dict:
    d = o[o["primary_payment_type"].notna()]
    ct = pd.crosstab(d["primary_payment_type"], d["order_status"])
    chi2, p, dof, exp = stats.chi2_contingency(ct)
    merged = False
    if (exp < min_expected).any():  # merge rare statuses into 'other' so expected counts are valid
        rare = ct.sum()[ct.sum() / ct.values.sum() < 0.01].index
        d = d.assign(order_status=d["order_status"].where(~d["order_status"].isin(rare), "other"))
        ct = pd.crosstab(d["primary_payment_type"], d["order_status"])
        chi2, p, dof, exp = stats.chi2_contingency(ct)
        merged = True
    n = ct.values.sum()
    v = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    cancel = (ct["canceled"] / ct.sum(axis=1)) if "canceled" in ct else None
    sig = p < ALPHA
    extra = (f" Cancellation rate by payment type: {', '.join(f'{k} {x:.2%}' for k, x in cancel.items())}."
             if cancel is not None else "")
    return {
        "title": "Chi-Square: Payment method vs Order status",
        "H0": "Payment method and order status are independent",
        "H1": "Payment method and order status are associated",
        "test": "Chi-square test of independence",
        "assumptions": ["Categorical variables, each order counted once - OK",
                        f"Expected counts >= {min_expected}: {'rare statuses merged into other' if merged else 'satisfied'}; "
                        f"min expected = {exp.min():.1f}"],
        "stat": f"chi2 = {chi2:.2f}, dof = {dof}", "p_value": p, "decision": _decision(p),
        "effect_size": f"Cramer's V = {v:.3f}",
        "crosstab": ct,
        "insight": (("Payment method is significantly associated with order outcome" if sig else
                     "No significant association between payment method and order outcome")
                    + f" (Cramer's V = {v:.3f}, {'negligible' if v < .1 else 'small' if v < .3 else 'moderate/strong'} effect)."
                    + extra),
    }


def run_all(o: pd.DataFrame) -> list:
    return [ttest_delivery_vs_review(o), anova_category_vs_value(o), chi_square_payment_vs_status(o)]


def to_markdown(results: list) -> str:
    out = ["# Statistical Analysis Results\n", f"Significance level alpha = {ALPHA}\n"]
    for r in results:
        out += [f"## {r['title']}\n", f"- **H0:** {r['H0']}", f"- **H1:** {r['H1']}", f"- **Test:** {r['test']}",
                "- **Assumptions:**"] + [f"  - {a}" for a in r["assumptions"]]
        out += [f"- **Statistic:** {r['stat']}", f"- **p-value:** {'< 1e-300 (below float precision)' if r['p_value'] < 1e-300 else format(r['p_value'], '.4g')}", f"- **Decision:** {r['decision']}",
                f"- **Effect size:** {r['effect_size']}", f"- **Business insight:** {r['insight']}\n"]
    return "\n".join(out)
