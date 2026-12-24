
from pathlib import Path
import json

import duckdb
import numpy as np
import pandas as pd

from scipy.stats import (
    chisquare,
    chi2_contingency,
    ttest_ind,
    t
)

from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.multitest import multipletests


ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "data" / "processed" / "zippto.duckdb"
SQL = ROOT / "sql" / "experiment_analysis.sql"
REPORTS = ROOT / "reports" / "experiment"

REPORTS.mkdir(parents=True, exist_ok=True)

ALPHA = 0.05
BOOTSTRAP_ITERATIONS = 2000
rng = np.random.default_rng(42)


# ==================================================
# 1. BUILD EXPERIMENT DATASET
# ==================================================

conn = duckdb.connect(str(DB))

try:

    conn.execute(SQL.read_text(encoding="utf-8"))

    customers = conn.execute("""
        SELECT *
        FROM v_experiment_customers
    """).df()

    weekly = conn.execute("""
        SELECT *
        FROM v_experiment_weekly
    """).df()

    zero_order_cost = conn.execute("""
        SELECT COALESCE(SUM(unallocated_cost), 0)
        FROM v_unallocated_night_cost
    """).fetchone()[0]

    fee_audit = conn.execute("""
        SELECT
            experiment_group,
            COUNT(*) AS night_orders,

            COUNT(*) FILTER (
                WHERE delivery_fee = 0
            ) AS zero_fee_orders,

            AVG(delivery_fee) AS average_fee,

            SUM(delivery_fee) AS total_fees

        FROM v_night_orders

        GROUP BY experiment_group
    """).df()

finally:

    conn.close()


assert customers["customer_id"].is_unique
assert len(customers) == 42000
assert len(weekly) == len(customers) * 8

assert not weekly.duplicated(
    ["customer_id", "experiment_week"]
).any()

assert customers["night_orders"].sum() == 29343

assert (
    weekly["night_orders"].sum()
    == customers["night_orders"].sum()
)

assert set(customers["experiment_group"]) == {
    "control", "free_delivery"
}


control = customers.loc[
    customers["experiment_group"] == "control"
].copy()

treatment = customers.loc[
    customers["experiment_group"] == "free_delivery"
].copy()

n_c = len(control)
n_t = len(treatment)


print("\n===== EXPERIMENT DATASET =====")
print("Assigned customers:", len(customers))
print("Control:", n_c)
print("Treatment:", n_t)
print("Customer-week records:", len(weekly))


# ==================================================
# 2. RANDOMISATION CHECKS
# ==================================================

srm = chisquare(
    [n_c, n_t],
    f_exp=[len(customers) / 2] * 2
)

city_table = pd.crosstab(
    customers["city"],
    customers["experiment_group"]
)

city_chi2, city_p, _, _ = chi2_contingency(
    city_table
)

randomisation = pd.DataFrame([

    {
        "test": "Sample ratio mismatch",
        "statistic": srm.statistic,
        "p_value": srm.pvalue,
        "flagged": srm.pvalue < ALPHA
    },

    {
        "test": "City distribution balance",
        "statistic": city_chi2,
        "p_value": city_p,
        "flagged": city_p < ALPHA
    }

])

print("\n===== RANDOMISATION CHECKS =====")
print(randomisation.to_string(index=False))

randomisation.to_csv(
    REPORTS / "randomisation_checks.csv",
    index=False
)

city_table.to_csv(
    REPORTS / "city_assignment_balance.csv"
)

print("\n===== DELIVERY FEE AUDIT =====")
print(fee_audit.to_string(index=False))

fee_audit.to_csv(
    REPORTS / "delivery_fee_audit.csv",
    index=False
)


# ==================================================
# 3. PRE-EXPERIMENT BALANCE
# ==================================================

baseline_rows = []

for metric in [
    "pre_orders",
    "pre_gmv",
    "pre_margin"
]:

    c = control[metric].to_numpy(dtype=float)
    tr = treatment[metric].to_numpy(dtype=float)

    pooled_sd = np.sqrt(
        (c.var(ddof=1) + tr.var(ddof=1)) / 2
    )

    smd = (
        (tr.mean() - c.mean()) / pooled_sd
        if pooled_sd > 0
        else np.nan
    )

    baseline_rows.append({

        "metric": metric,
        "control_mean": c.mean(),
        "treatment_mean": tr.mean(),
        "standardised_mean_difference": smd,
        "potential_imbalance": abs(smd) >= 0.10

    })


baseline = pd.DataFrame(baseline_rows)

print("\n===== BASELINE BALANCE =====")
print(baseline.to_string(index=False))

baseline.to_csv(
    REPORTS / "baseline_balance.csv",
    index=False
)


# ==================================================
# 4. GROUP-LEVEL DESCRIPTIVE METRICS
# ==================================================

group_rows = []

for name, data in customers.groupby(
    "experiment_group"
):

    assigned = len(data)

    active = int(data["night_converted"].sum())
    repeat = int(data["night_repeated"].sum())

    orders = data["night_orders"].sum()
    gmv = data["night_gmv"].sum()

    variable_margin = data[
        "night_variable_margin"
    ].sum()

    allocated_margin = data[
        "night_margin"
    ].sum()

    group_rows.append({

        "experiment_group": name,

        "assigned_users": assigned,
        "converted_users": active,
        "repeat_users": repeat,

        "conversion_rate_pct":
            100 * active / assigned,

        "repeat_rate_pct":
            100 * repeat / active
            if active else np.nan,

        "night_orders": orders,

        "orders_per_assigned_user":
            orders / assigned,

        "orders_per_active_user":
            orders / active
            if active else np.nan,

        "night_gmv": gmv,

        "average_order_value":
            gmv / orders
            if orders else np.nan,

        "delivery_fees":
            data["night_delivery_fees"].sum(),

        "delivery_fee_per_order":
            data["night_delivery_fees"].sum()
            / orders if orders else np.nan,

        "variable_margin": variable_margin,

        "variable_margin_per_user":
            variable_margin / assigned,

        "allocated_margin": allocated_margin,

        "allocated_margin_per_user":
            allocated_margin / assigned,

        "allocated_margin_per_order":
            allocated_margin / orders
            if orders else np.nan,

        "day_orders_per_user":
            data["day_orders"].mean()

    })


group_metrics = pd.DataFrame(group_rows)

group_metrics.to_csv(
    REPORTS / "group_metrics.csv",
    index=False
)

print("\n===== GROUP METRICS =====")
print(group_metrics.T.to_string())


# ==================================================
# 5. STATISTICAL TEST HELPERS
# ==================================================

test_rows = []


def add_test(
    metric,
    method,
    control_value,
    treatment_value,
    p_value,
    ci_low,
    ci_high
):

    difference = treatment_value - control_value

    relative_lift = (
        100 * difference / control_value
        if control_value > 0
        else np.nan
    )

    test_rows.append({

        "metric": metric,
        "method": method,

        "control": control_value,
        "treatment": treatment_value,

        "absolute_difference": difference,
        "relative_lift_pct": relative_lift,

        "ci_lower": ci_low,
        "ci_upper": ci_high,

        "p_value": p_value

    })


def welch_test(column, label):

    c = control[column].to_numpy(dtype=float)
    tr = treatment[column].to_numpy(dtype=float)

    result = ttest_ind(
        tr,
        c,
        equal_var=False
    )

    v_c = c.var(ddof=1) / len(c)
    v_t = tr.var(ddof=1) / len(tr)

    se = np.sqrt(v_c + v_t)

    df = (v_c + v_t) ** 2 / (
        v_c ** 2 / (len(c) - 1)
        + v_t ** 2 / (len(tr) - 1)
    )

    difference = tr.mean() - c.mean()

    critical = t.ppf(0.975, df)

    add_test(
        label,
        "Welch t-test",
        c.mean(),
        tr.mean(),
        result.pvalue,
        difference - critical * se,
        difference + critical * se
    )


# ==================================================
# 6. CONVERSION RATE
# ==================================================

converted_c = int(control["night_converted"].sum())
converted_t = int(treatment["night_converted"].sum())

p_c = converted_c / n_c
p_t = converted_t / n_t

z_stat, p_value = proportions_ztest(

    [converted_t, converted_c],

    [n_t, n_c]

)

conversion_se = np.sqrt(
    p_c * (1 - p_c) / n_c
    + p_t * (1 - p_t) / n_t
)

conversion_difference = p_t - p_c

add_test(

    "Night conversion rate (%)",
    "Two-proportion Z-test",

    p_c * 100,
    p_t * 100,

    p_value,

    100 * (
        conversion_difference - 1.96 * conversion_se
    ),

    100 * (
        conversion_difference + 1.96 * conversion_se
    )

)


# ==================================================
# 7. FREQUENCY AND PROFITABILITY
# ==================================================

welch_test(
    "night_orders",
    "Night orders per assigned user"
)

welch_test(
    "night_variable_margin",
    "Night variable margin per assigned user"
)

welch_test(
    "night_margin",
    "Allocated night margin per assigned user"
)

welch_test(
    "day_orders",
    "Day orders per assigned user"
)


# ==================================================
# 8. CUSTOMER-CLUSTERED AOV BOOTSTRAP
# ==================================================

# Resample customers rather than individual orders.
# Each sampled customer retains all their orders.

c_gmv = control["night_gmv"].to_numpy(dtype=float)
c_orders = control["night_orders"].to_numpy(dtype=float)

t_gmv = treatment["night_gmv"].to_numpy(dtype=float)
t_orders = treatment["night_orders"].to_numpy(dtype=float)

aov_c = c_gmv.sum() / c_orders.sum()
aov_t = t_gmv.sum() / t_orders.sum()

observed_difference = aov_t - aov_c

bootstrap_differences = np.empty(
    BOOTSTRAP_ITERATIONS
)

for i in range(BOOTSTRAP_ITERATIONS):

    c_index = rng.integers(
        0, n_c, size=n_c
    )

    t_index = rng.integers(
        0, n_t, size=n_t
    )

    sample_c = (
        c_gmv[c_index].sum()
        / c_orders[c_index].sum()
    )

    sample_t = (
        t_gmv[t_index].sum()
        / t_orders[t_index].sum()
    )

    bootstrap_differences[i] = sample_t - sample_c


ci_low, ci_high = np.percentile(
    bootstrap_differences,
    [2.5, 97.5]
)

# Approximate two-sided centred bootstrap p-value.
centred = (
    bootstrap_differences - observed_difference
)

bootstrap_p = (
    1 + np.sum(
        np.abs(centred)
        >= abs(observed_difference)
    )
) / (BOOTSTRAP_ITERATIONS + 1)


add_test(

    "Night average order value",
    "Customer-clustered bootstrap",

    aov_c,
    aov_t,

    bootstrap_p,
    ci_low,
    ci_high

)


# ==================================================
# 9. FREQUENCY BOOTSTRAP
# ==================================================

frequency_lifts = np.empty(
    BOOTSTRAP_ITERATIONS
)

for i in range(BOOTSTRAP_ITERATIONS):

    c_sample = rng.choice(
        c_orders,
        size=n_c,
        replace=True
    )

    t_sample = rng.choice(
        t_orders,
        size=n_t,
        replace=True
    )

    frequency_lifts[i] = 100 * (
        t_sample.mean() / c_sample.mean() - 1
    )


lift_ci_low, lift_ci_high = np.percentile(
    frequency_lifts,
    [2.5, 97.5]
)


# ==================================================
# 10. MULTIPLE TESTING CORRECTION
# ==================================================

tests = pd.DataFrame(test_rows)

reject, adjusted_p, _, _ = multipletests(
    tests["p_value"],
    alpha=ALPHA,
    method="holm"
)

tests["adjusted_p_value"] = adjusted_p
tests["significant_after_holm"] = reject

tests.to_csv(
    REPORTS / "hypothesis_tests.csv",
    index=False
)

print("\n===== HYPOTHESIS TESTS =====")
print(tests.to_string(index=False))

print("\nFrequency relative lift 95% CI:")
print(lift_ci_low, lift_ci_high)


# ==================================================
# 11. WEEKLY EXPERIMENT PERFORMANCE
# ==================================================

weekly["converted"] = (
    weekly["night_orders"] > 0
).astype(int)

weekly_metrics = (

    weekly.groupby(
        ["experiment_week", "experiment_group"]
    )

    .agg(

        assigned_users=("customer_id", "size"),

        active_users=("converted", "sum"),

        orders=("night_orders", "sum"),

        gmv=("night_gmv", "sum"),

        variable_margin=("variable_margin", "sum"),

        allocated_margin=("allocated_margin", "sum")

    )

    .reset_index()

)

weekly_metrics["orders_per_user"] = (

    weekly_metrics["orders"]
    / weekly_metrics["assigned_users"]

)

weekly_metrics["conversion_rate_pct"] = (

    100 * weekly_metrics["active_users"]
    / weekly_metrics["assigned_users"]

)

weekly_metrics["variable_margin_per_user"] = (

    weekly_metrics["variable_margin"]
    / weekly_metrics["assigned_users"]

)

weekly_pivot = weekly_metrics.pivot(

    index="experiment_week",
    columns="experiment_group",
    values="orders_per_user"

).reset_index()

weekly_pivot["lift_pct"] = 100 * (

    weekly_pivot["free_delivery"]
    / weekly_pivot["control"] - 1

)

weekly_metrics.to_csv(
    REPORTS / "weekly_experiment.csv",
    index=False
)

weekly_pivot.to_csv(
    REPORTS / "weekly_lift.csv",
    index=False
)

print("\n===== WEEKLY EXPERIMENT LIFT =====")
print(weekly_pivot.to_string(index=False))


# ==================================================
# 12. CUSTOMER RETENTION COHORTS
# ==================================================

active_weeks = weekly.loc[
    weekly["night_orders"] > 0
].copy()

active_weeks["cohort_week"] = (

    active_weeks.groupby("customer_id")[
        "experiment_week"
    ].transform("min")

)

active_weeks["weeks_since_first_order"] = (

    active_weeks["experiment_week"]
    - active_weeks["cohort_week"]

)

cohort_sizes = (

    active_weeks.loc[
        active_weeks["weeks_since_first_order"] == 0
    ]

    .groupby(
        ["experiment_group", "cohort_week"]
    )["customer_id"]

    .nunique()
    .rename("cohort_size")
    .reset_index()

)

retention = (

    active_weeks.groupby([

        "experiment_group",
        "cohort_week",
        "weeks_since_first_order"

    ])["customer_id"]

    .nunique()
    .rename("retained_customers")
    .reset_index()

)

# Include observable periods with zero retained users.
cohort_calendar = cohort_sizes.merge(

    pd.DataFrame({
        "weeks_since_first_order": range(8)
    }),

    how="cross"

)

cohort_calendar = cohort_calendar.loc[

    cohort_calendar["cohort_week"]
    + cohort_calendar["weeks_since_first_order"]
    <= 8

]

retention = cohort_calendar.merge(

    retention,

    on=[
        "experiment_group",
        "cohort_week",
        "weeks_since_first_order"
    ],

    how="left"

)

retention["retained_customers"] = (

    retention["retained_customers"]
    .fillna(0)
    .astype(int)

)

retention["retention_rate_pct"] = 100 * (

    retention["retained_customers"]
    / retention["cohort_size"]

)

retention.to_csv(
    REPORTS / "customer_retention.csv",
    index=False
)


# ==================================================
# 13. INCREMENTAL FINANCIAL IMPACT
# ==================================================

control_frequency = control["night_orders"].mean()
treatment_frequency = treatment["night_orders"].mean()

frequency_lift = 100 * (

    treatment_frequency / control_frequency - 1

)

incremental_orders = (

    treatment_frequency - control_frequency

) * n_t

incremental_variable_margin = (

    treatment["night_variable_margin"].mean()
    - control["night_variable_margin"].mean()

) * n_t

incremental_allocated_margin = (

    treatment["night_margin"].mean()
    - control["night_margin"].mean()

) * n_t

total_night_margin = (

    customers["night_margin"].sum()
    - zero_order_cost

)

assert np.isclose(
    total_night_margin,
    -631513.43,
    atol=0.01
)


summary = {

    "assigned_customers": len(customers),

    "control_users": n_c,

    "treatment_users": n_t,

    "srm_p_value": float(srm.pvalue),

    "city_balance_p_value": float(city_p),

    "frequency_lift_pct": float(frequency_lift),

    "frequency_lift_ci_lower": float(lift_ci_low),

    "frequency_lift_ci_upper": float(lift_ci_high),

    "estimated_incremental_orders":
        float(incremental_orders),

    "estimated_incremental_variable_margin":
        float(incremental_variable_margin),

    "estimated_incremental_allocated_margin":
        float(incremental_allocated_margin),

    "total_night_margin":
        float(total_night_margin),

    "unallocated_store_cost":
        float(zero_order_cost),

    "bootstrap_iterations":
        BOOTSTRAP_ITERATIONS

}


with open(

    REPORTS / "experiment_summary.json",

    "w",

    encoding="utf-8"

) as file:

    json.dump(summary, file, indent=4)


print("\n===== EXPERIMENT SUMMARY =====")
print(json.dumps(summary, indent=4))

print("\nAll experiment dataset validations passed.")
print("Experiment analysis completed successfully.")
