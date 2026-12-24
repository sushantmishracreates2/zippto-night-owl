
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from scipy.stats import ttest_ind, t
from statsmodels.stats.proportion import proportions_ztest

ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "data" / "processed" / "zippto.duckdb"
REPORTS = ROOT / "reports" / "experiment"

REPORTS.mkdir(parents=True, exist_ok=True)

conn = duckdb.connect(str(DB), read_only=True)

try:

    customers = conn.execute("""
        SELECT *
        FROM v_experiment_customers
    """).df()

    weekly = conn.execute("""
        SELECT *
        FROM v_experiment_weekly
    """).df()

    sensitivity = conn.execute("""
        SELECT
            city,
            hour_band,
            orders,
            ROUND(total_contribution_margin, 2)
                AS original_margin,
            ROUND(
                refund_amount * gross_margin_on_goods,
                2
            ) AS refund_margin_adjustment,
            ROUND(
                total_contribution_margin
                - refund_amount * gross_margin_on_goods,
                2
            ) AS adjusted_margin,
            ROUND(
                (
                    total_contribution_margin
                    - refund_amount * gross_margin_on_goods
                ) / NULLIF(orders, 0),
                2
            ) AS adjusted_margin_per_order
        FROM v_city_economics
        CROSS JOIN dim_cost_config
        ORDER BY hour_band, adjusted_margin_per_order
    """).df()

finally:
    conn.close()


# ==================================================
# 1. FORMAL NOVELTY EFFECT TEST
# ==================================================

weekly["period"] = np.where(
    weekly["experiment_week"] <= 4,
    "early",
    "late"
)

period_orders = (
    weekly.groupby([
        "customer_id",
        "experiment_group",
        "period"
    ])["night_orders"]
    .sum()
    .unstack("period")
    .reset_index()
)

# Average weekly orders in late period
# minus average weekly orders in early period.

period_orders["frequency_change"] = (
    period_orders["late"]
    - period_orders["early"]
) / 4

c = period_orders.loc[
    period_orders["experiment_group"] == "control",
    "frequency_change"
].to_numpy()

tr = period_orders.loc[
    period_orders["experiment_group"] == "free_delivery",
    "frequency_change"
].to_numpy()

novelty_test = ttest_ind(
    tr,
    c,
    equal_var=False
)

difference = tr.mean() - c.mean()

v_c = c.var(ddof=1) / len(c)
v_t = tr.var(ddof=1) / len(tr)

se = np.sqrt(v_c + v_t)

df = (v_c + v_t) ** 2 / (
    v_c ** 2 / (len(c) - 1)
    + v_t ** 2 / (len(tr) - 1)
)

critical = t.ppf(0.975, df)

novelty = pd.DataFrame([{

    "control_weekly_frequency_change": c.mean(),

    "treatment_weekly_frequency_change": tr.mean(),

    "change_in_treatment_effect": difference,

    "ci_lower": difference - critical * se,

    "ci_upper": difference + critical * se,

    "p_value": novelty_test.pvalue,

    "significant": novelty_test.pvalue < 0.05

}])

print("\n===== NOVELTY EFFECT TEST =====")
print(novelty.to_string(index=False))

novelty.to_csv(
    REPORTS / "novelty_effect_test.csv",
    index=False
)


# ==================================================
# 2. REPEAT BEHAVIOUR — INTENTION TO TREAT
# ==================================================

control = customers.loc[
    customers["experiment_group"] == "control"
]

treatment = customers.loc[
    customers["experiment_group"] == "free_delivery"
]

repeat_c = int(control["night_repeated"].sum())
repeat_t = int(treatment["night_repeated"].sum())

n_c = len(control)
n_t = len(treatment)

p_c = repeat_c / n_c
p_t = repeat_t / n_t

_, repeat_p = proportions_ztest(
    [repeat_t, repeat_c],
    [n_t, n_c]
)

repeat_se = np.sqrt(
    p_c * (1 - p_c) / n_c
    + p_t * (1 - p_t) / n_t
)

repeat_difference = p_t - p_c

repeat_results = pd.DataFrame([{

    "control_repeat_users": repeat_c,

    "treatment_repeat_users": repeat_t,

    "control_repeat_rate_pct": 100 * p_c,

    "treatment_repeat_rate_pct": 100 * p_t,

    "difference_percentage_points":
        100 * repeat_difference,

    "ci_lower": 100 * (
        repeat_difference - 1.96 * repeat_se
    ),

    "ci_upper": 100 * (
        repeat_difference + 1.96 * repeat_se
    ),

    "p_value": repeat_p,

    "significant": repeat_p < 0.05

}])

print("\n===== ITT REPEAT BEHAVIOUR =====")
print(repeat_results.to_string(index=False))

repeat_results.to_csv(
    REPORTS / "repeat_behaviour_test.csv",
    index=False
)


# ==================================================
# 3. BONUS: DAYTIME ORDERING IMPACT
# ==================================================

customers["night_user"] = (
    customers["night_orders"] > 0
)

# All pre-launch delivered orders are daytime orders
# in the validated dataset.

customers["day_order_change"] = (
    customers["day_orders"]
    - customers["pre_orders"]
)

daytime = (
    customers.groupby("night_user")
    .agg(
        customers=("customer_id", "size"),

        pre_day_orders_per_user=(
            "pre_orders", "mean"
        ),

        post_day_orders_per_user=(
            "day_orders", "mean"
        ),

        day_order_change_per_user=(
            "day_order_change", "mean"
        ),

        post_day_gmv_per_user=(
            "day_gmv", "mean"
        ),

        post_day_margin_per_user=(
            "day_margin", "mean"
        )
    )
    .reset_index()
)

daytime["day_order_change_pct"] = (
    100
    * daytime["day_order_change_per_user"]
    / daytime["pre_day_orders_per_user"]
    .replace(0, np.nan)
)

print("\n===== DAYTIME ORDERING IMPACT =====")
print(daytime.to_string(index=False))

daytime.to_csv(
    REPORTS / "daytime_ordering_impact.csv",
    index=False
)


# ==================================================
# 4. RANDOMISED DAYTIME SPILLOVER ANALYSIS
# ==================================================

c_change = customers.loc[
    customers["experiment_group"] == "control",
    "day_order_change"
].to_numpy()

t_change = customers.loc[
    customers["experiment_group"] == "free_delivery",
    "day_order_change"
].to_numpy()

spillover_test = ttest_ind(
    t_change,
    c_change,
    equal_var=False
)

spillover = pd.DataFrame([{

    "control_day_order_change": c_change.mean(),

    "treatment_day_order_change": t_change.mean(),

    "difference": (
        t_change.mean() - c_change.mean()
    ),

    "p_value": spillover_test.pvalue,

    "significant": spillover_test.pvalue < 0.05

}])

print("\n===== RANDOMISED DAYTIME SPILLOVER =====")
print(spillover.to_string(index=False))

spillover.to_csv(
    REPORTS / "daytime_spillover_test.csv",
    index=False
)


# ==================================================
# 5. REFUND SENSITIVITY
# ==================================================

print("\n===== REFUND SENSITIVITY =====")
print(sensitivity.to_string(index=False))

sensitivity.to_csv(
    ROOT / "reports" / "unit_economics"
    / "refund_sensitivity.csv",
    index=False
)

print("\nAll supplementary analyses completed.")
