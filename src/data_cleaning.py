
from pathlib import Path
import pandas as pd
import json

# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")
START_DATE = pd.Timestamp("2026-08-03")
END_DATE = pd.Timestamp("2026-11-23")

audit = []


def log_audit(issue, before, after, action):
    audit.append({
        "issue": issue,
        "before": int(before),
        "after": int(after),
        "action": action
    })

    print(f"{issue}: {before:,} -> {after:,}")


# ==================================================
# 2. LOAD DATA
# ==================================================

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
experiment = pd.read_csv(RAW / "experiment_assignment.csv")
rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")

with open(RAW / "cost_sheet.json", encoding="utf-8") as file:
    cost_sheet = json.load(file)

raw_count = len(orders)
raw_utc_count = orders["created_at"].str.endswith("Z").sum()
raw_test_count = orders["is_test"].sum()
raw_refund_count = orders["status"].eq("REFUNDED").sum()

print("\n===== DATA CLEANING STARTED =====")
print(f"Raw records: {raw_count:,}")


# ==================================================
# 3. REMOVE EXACT DUPLICATES
# ==================================================

exact_duplicates = orders.duplicated().sum()

orders = orders.drop_duplicates().copy()

log_audit(
    "Exact duplicate rows",
    exact_duplicates,
    orders.duplicated().sum(),
    "Removed identical records"
)


# ==================================================
# 4. STANDARDISE CITY NAMES
# ==================================================

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

CANONICAL_CITIES = set(CITY_MAP.values())


def normalise_city(series):
    result = (
        series
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
    )

    if result.isna().any():
        unknown = series[result.isna()].unique()

        raise ValueError(
            f"Unknown city names: {unknown}"
        )

    return result


city_before = (~orders["city"].isin(
    CANONICAL_CITIES
)).sum()

orders["city"] = normalise_city(orders["city"])
customers["city"] = normalise_city(customers["city"])
stores["city"] = normalise_city(stores["city"])
riders["city"] = normalise_city(riders["city"])

log_audit(
    "Non-standard city names",
    city_before,
    (~orders["city"].isin(CANONICAL_CITIES)).sum(),
    "Standardised city aliases, case and whitespace"
)


# ==================================================
# 5. STANDARDISE TIMESTAMPS TO IST
# ==================================================

utc_mask = orders["created_at"].str.endswith("Z")

assert (
    utc_mask == orders["source_system"].eq("legacy_pos")
).all(), "Unexpected source-system timezone mismatch"

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns]"
)

# Convert UTC timestamps to Indian Standard Time
orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True,
        format="mixed"
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps are already in IST
orders.loc[~utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"],
        format="mixed"
    )
)

assert orders["created_at_ist"].notna().all(), (
    "Timestamp conversion failed"
)

log_audit(
    "UTC timestamps",
    utc_mask.sum(),
    0,
    "Converted UTC timestamps to IST"
)


# ==================================================
# 6. RECONCILE REPEATED ORDER IDS
# ==================================================

repeated_before = orders.duplicated("order_id").sum()

# Raw timestamp and source system may differ
# even when the underlying transaction is identical.
comparison_columns = [
    column for column in orders.columns
    if column not in ["created_at", "source_system"]
]

orders = orders.drop_duplicates(
    subset=comparison_columns
).copy()

# Check whether conflicting order IDs still remain
conflicts = orders[
    orders.duplicated("order_id", keep=False)
]

if not conflicts.empty:

    conflicts.sort_values("order_id").to_csv(
        REPORTS / "duplicate_conflicts.csv",
        index=False
    )

    raise ValueError(
        f"{len(conflicts)} conflicting rows remain. "
        "Inspect reports/duplicate_conflicts.csv "
        "before continuing."
    )

normalised_duplicates = repeated_before

log_audit(
    "Repeated IDs after exact deduplication",
    repeated_before,
    orders.duplicated("order_id").sum(),
    "Reconciled equivalent normalised transactions"
)


# ==================================================
# 7. REMOVE TEST ORDERS
# ==================================================

test_before = orders["is_test"].sum()

orders = orders.loc[~orders["is_test"]].copy()

log_audit(
    "Test transactions",
    test_before,
    orders["is_test"].sum(),
    "Excluded test transactions"
)


# ==================================================
# 8. VALIDATE PRIMARY AND FOREIGN KEYS
# ==================================================

primary_keys = [
    (customers, "customer_id"),
    (stores, "store_id"),
    (riders, "rider_id"),
    (experiment, "customer_id"),
    (rider_cost, "hour")
]

for table, key in primary_keys:

    assert table[key].notna().all(), (
        f"Missing primary key: {key}"
    )

    assert table[key].is_unique, (
        f"Duplicate primary key: {key}"
    )

foreign_keys = [
    ("customer_id", customers),
    ("store_id", stores),
    ("rider_id", riders)
]

for key, dimension in foreign_keys:

    invalid = (~orders[key].isin(dimension[key])).sum()

    log_audit(
        f"Invalid foreign key: {key}",
        invalid,
        invalid,
        "Referential integrity validation"
    )

    assert invalid == 0, (
        f"Invalid references for {key}"
    )

assert set(experiment["customer_id"]) == set(
    customers["customer_id"]
), "Experiment assignment coverage mismatch"

assert set(rider_cost["hour"]) == set(range(24))

assert set(experiment["experiment_group"]) == {
    "control", "free_delivery"
}


# ==================================================
# 9. SEPARATE TRANSACTIONS BY STATUS
# ==================================================

assert set(orders["status"]).issubset({
    "DELIVERED", "REFUNDED", "CANCELLED"
})

delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

cancelled = orders[
    orders["status"] == "CANCELLED"
].copy()

assert (
    len(delivered) + len(refunds) + len(cancelled)
    == len(orders)
)

log_audit(
    "Cancelled rows in delivered dataset",
    len(cancelled),
    0,
    "Retained separately; excluded from delivered KPIs"
)


# ==================================================
# 10. LINK REFUNDS TO ORIGINAL ORDERS
# ==================================================

assert refunds["gmv"].lt(0).all(), (
    "Unexpected non-negative refund value"
)

assert refunds["order_id"].str.endswith("-R").all(), (
    "Unexpected refund identifier format"
)

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

refunds["refund_amount"] = -refunds["gmv"]

unmatched = refunds[
    ~refunds["original_order_id"].isin(
        delivered["order_id"]
    )
]

if not unmatched.empty:

    unmatched.to_csv(
        REPORTS / "unmatched_refunds.csv",
        index=False
    )

    raise ValueError(
        f"{len(unmatched)} unmatched refunds found"
    )

# Validate that refunds belong to the same customer
# and store as their corresponding delivered orders.
refund_check = refunds.merge(
    delivered[["order_id", "customer_id", "store_id"]],
    left_on="original_order_id",
    right_on="order_id",
    suffixes=("_refund", "_original"),
    validate="many_to_one"
)

assert (
    refund_check["customer_id_refund"]
    == refund_check["customer_id_original"]
).all(), "Refund customer mismatch"

assert (
    refund_check["store_id_refund"]
    == refund_check["store_id_original"]
).all(), "Refund store mismatch"

refund_summary = (
    refunds.groupby("original_order_id")["refund_amount"]
    .sum()
)

delivered["refund_amount"] = (
    delivered["order_id"]
    .map(refund_summary)
    .fillna(0)
)

delivered["net_gmv"] = (
    delivered["gmv"] - delivered["refund_amount"]
).round(2)

log_audit(
    "Refund rows counted as delivered orders",
    len(refunds),
    0,
    "Linked refunds to original delivered orders"
)


# ==================================================
# 11. FEATURE ENGINEERING
# ==================================================

delivered["order_date"] = (
    delivered["created_at_ist"].dt.normalize()
)

delivered["order_hour"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["is_night"] = (
    delivered["order_hour"].between(0, 3)
)

delivered["hour_band"] = "Day"

delivered.loc[
    delivered["is_night"], "hour_band"
] = "Night"

delivered["is_post_launch"] = (
    delivered["created_at_ist"] >= LAUNCH_DATE
)

delivered["week_number"] = (
    (delivered["order_date"] - START_DATE).dt.days
    // 7 + 1
)

delivered["is_on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

delivered = delivered.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

delivered = delivered.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

# Convert dimension date columns
customers["signup_date"] = pd.to_datetime(
    customers["signup_date"]
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"]
)


# ==================================================
# 12. FINAL DATA VALIDATION
# ==================================================

assert delivered["order_id"].is_unique

assert delivered["gmv"].ge(0).all()

assert delivered["discount"].ge(0).all()

assert delivered["discount"].le(
    delivered["gmv"]
).all()

assert delivered["delivery_fee"].ge(0).all()

assert delivered["delivered_minutes"].notna().all()

assert delivered["delivered_minutes"].ge(0).all()

assert delivered["promised_minutes"].gt(0).all()

assert delivered["net_gmv"].ge(-0.01).all()

assert delivered["experiment_group"].notna().all()

assert delivered["week_number"].between(1, 16).all()

assert delivered["created_at_ist"].ge(START_DATE).all()

assert delivered["created_at_ist"].lt(END_DATE).all()

assert not delivered["is_test"].any()

assert abs(
    delivered["refund_amount"].sum()
    - refunds["refund_amount"].sum()
) < 0.01, "Refund amount reconciliation failed"

# Validate order city against store city
store_city = delivered["store_id"].map(
    stores.set_index("store_id")["city"]
)

assert delivered["city"].eq(store_city).all(), (
    "Order city and store city mismatch"
)

# Check unexpected night orders
unexpected_night = delivered[
    delivered["is_night"]
    & (
        ~delivered["is_post_launch"]
        | ~delivered["night_enabled"]
    )
]

if not unexpected_night.empty:

    unexpected_night.to_csv(
        REPORTS / "unexpected_night_orders.csv",
        index=False
    )

    print(
        f"WARNING: {len(unexpected_night)} "
        "unexpected night orders require investigation."
    )

# Reconcile raw and cleaned record counts
assert (
    raw_count
    == exact_duplicates
    + normalised_duplicates
    + test_before
    + len(delivered)
    + len(refunds)
    + len(cancelled)
), "Record count reconciliation failed"

print("\nAll mandatory validation assertions passed.")


# ==================================================
# 13. EXPORT CLEANED DATASETS
# ==================================================

tables = {
    "fact_orders": delivered,
    "fact_refunds": refunds,
    "fact_cancelled": cancelled,
    "dim_customers": customers,
    "dim_stores": stores,
    "dim_riders": riders,
    "dim_experiment": experiment,
    "dim_rider_cost": rider_cost
}

for name, dataframe in tables.items():

    dataframe.to_parquet(
        PROCESSED / f"{name}.parquet",
        index=False
    )

    print(f"Exported {name}: {len(dataframe):,} rows")


# ==================================================
# 14. EXPORT DATA QUALITY AUDIT
# ==================================================

audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    REPORTS / "data_quality_audit.csv",
    index=False
)

summary = {
    "raw_order_rows": raw_count,
    "raw_utc_rows": int(raw_utc_count),
    "raw_test_rows": int(raw_test_count),
    "raw_refund_rows": int(raw_refund_count),
    "exact_duplicates_removed": int(exact_duplicates),
    "normalised_duplicates_removed": int(
        normalised_duplicates
    ),
    "total_duplicates_removed": int(
        exact_duplicates + normalised_duplicates
    ),
    "test_rows_removed": int(test_before),
    "clean_delivered_orders": len(delivered),
    "clean_refund_rows": len(refunds),
    "clean_cancelled_rows": len(cancelled),
    "unexpected_night_orders": len(unexpected_night),
    "missing_delivered_minutes": int(
        delivered["delivered_minutes"].isna().sum()
    ),
    "total_refund_amount": round(
        float(refunds["refund_amount"].sum()), 2
    )
}

with open(
    REPORTS / "cleaning_summary.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(summary, file, indent=4)

print("\n===== FINAL CLEANING SUMMARY =====")
print(json.dumps(summary, indent=4))

print("\nData cleaning completed successfully.")
