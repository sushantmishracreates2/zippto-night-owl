
from pathlib import Path
import json
import math
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
ANSWERS = REPORTS / "business_questions"

checks = []


def verify(label, actual, expected, tolerance=0.005001):

    if isinstance(actual, str):
        passed = actual == expected
    else:
        passed = math.isclose(
            float(actual),
            float(expected),
            rel_tol=0,
            abs_tol=tolerance
        )

    checks.append({
        "check": label,
        "pandas_result": actual,
        "sql_result": expected,
        "passed": passed
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {label}: {actual} vs {expected}")


def answer(number):
    return pd.read_csv(
        ANSWERS / f"q{number:02d}.csv"
    )


# ==================================================
# 1. LOAD DATA
# ==================================================

orders = pd.read_parquet(
    PROCESSED / "fact_orders.parquet"
)

stores = pd.read_parquet(
    PROCESSED / "dim_stores.parquet"
)

experiment = pd.read_parquet(
    PROCESSED / "dim_experiment.parquet"
)

rider_cost = pd.read_csv(
    RAW / "cost_rider_by_hour.csv"
)

raw_orders = pd.read_csv(RAW / "orders.csv")

with open(
    RAW / "cost_sheet.json",
    encoding="utf-8"
) as file:
    costs = json.load(file)


# Reconstruct time definitions independently
timestamps = pd.to_datetime(
    orders["created_at_ist"]
)

orders["check_date"] = timestamps.dt.normalize()
orders["check_hour"] = timestamps.dt.hour

orders["check_night"] = (
    orders["check_hour"].between(0, 3)
)

orders["check_band"] = (
    orders["check_night"]
    .map({True: "Night", False: "Day"})
)

orders["check_net_gmv"] = (
    orders["gmv"] - orders["refund_amount"]
)

post = orders.loc[
    (timestamps >= pd.Timestamp("2026-09-28"))
    & (timestamps < pd.Timestamp("2026-11-23"))
].copy()

night = post.loc[post["check_night"]].copy()

day = post.loc[~post["check_night"]].copy()

print("\n===== INDEPENDENT VERIFICATION =====")


# ==================================================
# Q1: DELIVERED ORDERS
# ==================================================

verify(
    "Q1 delivered orders",
    len(orders),
    answer(1).iloc[0]["delivered_orders"],
    0
)


# ==================================================
# Q2: NET GMV BY CITY
# ==================================================

city_gmv = (
    post.groupby("city")["check_net_gmv"]
    .sum()
    .sort_values(ascending=False)
)

for rank, (city, value) in enumerate(
    city_gmv.items(), start=1
):

    row = answer(2).set_index("city").loc[city]

    verify(
        f"Q2 {city} net GMV",
        value,
        row["net_gmv"]
    )

    verify(
        f"Q2 {city} rank",
        rank,
        row["city_rank"],
        0
    )


# ==================================================
# Q3: NIGHT SHARE
# ==================================================

verify(
    "Q3 night share",
    100 * len(night) / len(post),
    answer(3).iloc[0]["night_order_share_pct"]
)


# ==================================================
# Q4 AND Q5: AOV AND ON-TIME DELIVERY
# ==================================================

for band, data in [("Day", day), ("Night", night)]:

    verify(
        f"Q4 {band} AOV",
        data["gmv"].mean(),
        answer(4).set_index("hour_band")
        .loc[band, "average_order_value"]
    )

    on_time = (
        data["delivered_minutes"]
        <= data["promised_minutes"]
    ).mean() * 100

    verify(
        f"Q5 {band} on-time rate",
        on_time,
        answer(5).set_index("hour_band")
        .loc[band, "on_time_pct"]
    )


# ==================================================
# Q6 AND Q7: CONTRIBUTION MARGIN
# ==================================================

hourly_cost = rider_cost.set_index(
    "hour"
)["rider_cost_per_order"]

post["check_revenue"] = (
    (post["gmv"] - post["discount"])
    * costs["gross_margin_on_goods"]
    + post["delivery_fee"]
)

post["check_rider_cost"] = (
    post["check_hour"].map(hourly_cost)
)

assert post["check_rider_cost"].notna().all()

post["check_variable_margin"] = (
    post["check_revenue"]
    - post["check_rider_cost"]
    - costs["packaging_cost_per_order"]
)

# Build a complete store-night calendar
enabled = stores.loc[
    stores["night_enabled"],
    ["store_id", "city"]
]

calendar = pd.DataFrame({
    "night_date": pd.date_range(
        "2026-09-28",
        "2026-11-22",
        freq="D"
    )
})

ledger = enabled.merge(
    calendar,
    how="cross"
)

ledger["fixed_cost"] = costs[
    "night_store_cost_per_store_per_night_inr"
]

night_cost = ledger["fixed_cost"].sum()

for band in ["Day", "Night"]:

    subset = post.loc[
        post["check_band"] == band
    ]

    fixed_cost = (
        night_cost if band == "Night" else 0
    )

    margin = (
        subset["check_variable_margin"].sum()
        - fixed_cost
    )

    verify(
        f"Q6 {band} total margin",
        margin,
        answer(6).set_index("hour_band")
        .loc[band, "total_contribution_margin"]
    )

    verify(
        f"Q6 {band} margin per order",
        margin / len(subset),
        answer(6).set_index("hour_band")
        .loc[band, "margin_per_order"]
    )


city_night = (
    post.loc[post["check_night"]]
    .groupby("city")
    .agg(
        orders=("order_id", "size"),
        variable_margin=(
            "check_variable_margin", "sum"
        )
    )
)

city_night["fixed_cost"] = (
    ledger.groupby("city")["fixed_cost"].sum()
)

city_night["margin_per_order"] = (
    city_night["variable_margin"]
    - city_night["fixed_cost"]
) / city_night["orders"]

worst_city = city_night[
    "margin_per_order"
].idxmin()

verify(
    "Q7 worst city",
    worst_city,
    answer(7).iloc[0]["city"]
)

verify(
    "Q7 worst city margin",
    city_night.loc[worst_city, "margin_per_order"],
    answer(7).iloc[0]["margin_per_order"]
)


# ==================================================
# Q8: CUSTOMER REPEAT RATE
# ==================================================

customer_counts = night.groupby(
    "customer_id"
).size()

repeat_rate = (
    customer_counts.ge(2).mean() * 100
)

verify(
    "Q8 unique night customers",
    len(customer_counts),
    answer(8).iloc[0]["night_customers"],
    0
)

verify(
    "Q8 repeat rate",
    repeat_rate,
    answer(8).iloc[0]["repeat_rate_pct"]
)


# ==================================================
# Q9: REFUNDED GMV PERCENTAGE
# ==================================================

for band, data in [("Day", day), ("Night", night)]:

    refund_pct = (
        100 * data["refund_amount"].sum()
        / data["gmv"].sum()
    )

    verify(
        f"Q9 {band} refunded GMV",
        refund_pct,
        answer(9).set_index("hour_band")
        .loc[band, "refunded_gmv_pct"]
    )


# ==================================================
# Q10 AND Q11: RAW DATA QUALITY
# ==================================================

# Q10 assumes repeated raw order IDs have already
# been established as equivalent duplicates by ETL.

verify(
    "Q10 duplicate rows",
    raw_orders.duplicated("order_id").sum(),
    answer(10).iloc[0]["duplicate_rows_removed"],
    0
)

verify(
    "Q11 raw UTC rows",
    raw_orders["created_at"].str.endswith("Z").sum(),
    answer(11).iloc[0]["raw_utc_rows"],
    0
)


# ==================================================
# Q12: EXPERIMENT FREQUENCY AND LIFT
# ==================================================

users = experiment[
    ["customer_id", "experiment_group"]
].copy()

users["night_orders"] = (
    users["customer_id"]
    .map(customer_counts)
    .fillna(0)
)

frequency = users.groupby(
    "experiment_group"
)["night_orders"].mean()

q12 = answer(12).set_index("experiment_group")

for group, value in frequency.items():

    verify(
        f"Q12 {group} orders per user",
        value,
        q12.loc[group, "orders_per_assigned_user"],
        0.000000501
    )

lift = 100 * (
    frequency["free_delivery"]
    / frequency["control"] - 1
)

verify(
    "Q12 experiment lift",
    lift,
    q12.loc["free_delivery", "lift_vs_control_pct"]
)


# ==================================================
# EXPORT VERIFICATION RESULTS
# ==================================================

results = pd.DataFrame(checks)

results.to_csv(
    REPORTS / "analysis_verification.csv",
    index=False
)

passed = int(results["passed"].sum())

print("\n===== VERIFICATION SUMMARY =====")

print(f"Total checks: {len(results)}")
print(f"Passed: {passed}")
print(f"Failed: {len(results) - passed}")

assert results["passed"].all(), (
    "One or more verification checks failed."
)

print("\nAll independent checks passed.")
