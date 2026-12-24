from pathlib import Path
import json

import duckdb
import pandas as pd


# =========================================================
# CONFIGURATION
# =========================================================

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"
OUTPUT_DIR = ROOT / "dashboard_data"
REPORTS_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def export_parquet(con, query, filename):

    df = con.execute(query).df()

    path = OUTPUT_DIR / filename

    df.to_parquet(path, index=False)

    size_mb = path.stat().st_size / (1024 ** 2)

    print(
        f"{filename:<30} "
        f"{len(df):>10,} rows | "
        f"{size_mb:.3f} MB"
    )

    return df


def export_json(data, filename):

    path = OUTPUT_DIR / filename

    with open(path, "w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            indent=4,
            default=str
        )

    print(f"{filename:<30} Exported")


# =========================================================
# 1. ORDER METRICS
# =========================================================

ORDER_METRICS_QUERY = """
SELECT
    city,
    store_id,
    CAST(order_date AS DATE) AS order_date,
    week_number,
    order_hour,
    hour_band,
    experiment_group,
    is_post_launch,

    COUNT(*) AS orders,

    SUM(gmv) AS gross_gmv,
    SUM(net_gmv) AS net_gmv,
    SUM(refund_amount) AS refund_amount,

    SUM(discount) AS discount,
    SUM(delivery_fee) AS delivery_fee,

    SUM(net_revenue) AS net_revenue,
    SUM(rider_cost) AS rider_cost,
    SUM(packaging_cost) AS packaging_cost,

    SUM(variable_cost) AS variable_cost,

    SUM(variable_contribution_margin)
        AS variable_margin,

    SUM(allocated_store_cost)
        AS allocated_store_cost,

    SUM(contribution_margin)
        AS contribution_margin,

    COUNT(*) FILTER (
        WHERE is_on_time = TRUE
    ) AS on_time_orders,

    SUM(promised_minutes)
        AS total_promised_minutes,

    SUM(delivered_minutes)
        AS total_delivered_minutes

FROM v_order_margin

GROUP BY
    city,
    store_id,
    CAST(order_date AS DATE),
    week_number,
    order_hour,
    hour_band,
    experiment_group,
    is_post_launch

ORDER BY
    order_date,
    city,
    store_id,
    order_hour,
    experiment_group
"""


# =========================================================
# 2. EXACT REPEAT METRICS
# =========================================================

REPEAT_METRICS_QUERY = """
WITH customer_counts AS (

    SELECT

        COALESCE(city, 'All') AS city,

        COALESCE(store_id, 'All') AS store_id,

        COALESCE(hour_band, 'All') AS hour_band,

        COALESCE(
            CAST(week_number AS VARCHAR),
            'All'
        ) AS week,

        COALESCE(
            CAST(order_hour AS VARCHAR),
            'All'
        ) AS hour,

        COALESCE(
            experiment_group,
            'All'
        ) AS experiment_group,

        customer_id,

        COUNT(*) AS customer_orders

    FROM fact_orders

    WHERE is_post_launch = TRUE

    GROUP BY
        customer_id,
        CUBE(
            city,
            store_id,
            hour_band,
            week_number,
            order_hour,
            experiment_group
        )
)

SELECT

    city,
    store_id,
    hour_band,
    week,
    hour,
    experiment_group,

    COUNT(*) AS active_customers,

    COUNT(*) FILTER (
        WHERE customer_orders >= 2
    ) AS repeat_customers,

    SUM(customer_orders) AS orders,

    100.0 *
    COUNT(*) FILTER (
        WHERE customer_orders >= 2
    ) / NULLIF(COUNT(*), 0)
        AS repeat_rate

FROM customer_counts

GROUP BY
    city,
    store_id,
    hour_band,
    week,
    hour,
    experiment_group

ORDER BY
    city,
    store_id,
    hour_band,
    week,
    hour,
    experiment_group
"""


# =========================================================
# 3. STORE-NIGHT PERFORMANCE
# =========================================================

STORE_NIGHTS_QUERY = """
SELECT
    store_id,
    city,
    night_date,

    CAST(
        FLOOR(
            DATE_DIFF(
                'day',
                DATE '2026-08-03',
                night_date
            ) / 7.0
        ) + 1
        AS INTEGER
    ) AS week_number,

    night_orders,
    gross_gmv,
    refund_amount,
    net_gmv,
    net_revenue,
    rider_cost,
    packaging_cost,
    variable_margin,
    fixed_store_cost,
    fixed_cost_per_order,
    contribution_margin,

    contribution_margin > 0
        AS is_profitable,

    CASE
        WHEN night_orders > 0
        THEN contribution_margin / night_orders
        ELSE NULL
    END AS margin_per_order

FROM fact_store_nights

ORDER BY
    night_date,
    city,
    store_id
"""


# =========================================================
# 4. DAILY METRICS
# =========================================================

DAILY_METRICS_QUERY = """
SELECT
    CAST(order_date AS DATE) AS order_date,
    city,
    hour_band,
    is_post_launch,
    week_number,

    COUNT(*) AS orders,

    SUM(gmv) AS gross_gmv,
    SUM(net_gmv) AS net_gmv,

    SUM(net_revenue) AS net_revenue,

    SUM(variable_cost) AS variable_cost,

    SUM(variable_contribution_margin)
        AS variable_margin,

    SUM(allocated_store_cost)
        AS fixed_store_cost,

    SUM(contribution_margin)
        AS contribution_margin,

    COUNT(*) FILTER (
        WHERE is_on_time = TRUE
    ) AS on_time_orders

FROM v_order_margin

GROUP BY
    CAST(order_date AS DATE),
    city,
    hour_band,
    is_post_launch,
    week_number

ORDER BY
    order_date,
    city,
    hour_band
"""


# =========================================================
# 5. STORE DIRECTORY
# =========================================================

STORE_DIRECTORY_QUERY = """
SELECT
    store_id,
    city,
    night_enabled

FROM dim_stores

ORDER BY city, store_id
"""


# =========================================================
# 6. EXPERIMENT WEEKLY METRICS
# =========================================================

EXPERIMENT_WEEKLY_QUERY = """
SELECT

    week_number,
    experiment_week,
    experiment_group,

    COUNT(*) AS assigned_customers,

    COUNT(*) FILTER (
        WHERE night_orders > 0
    ) AS active_customers,

    SUM(night_orders) AS night_orders,

    SUM(night_gmv) AS night_gmv,

    SUM(delivery_fees) AS delivery_fees,

    SUM(variable_margin) AS variable_margin,

    SUM(allocated_margin) AS allocated_margin,

    AVG(night_orders)
        AS orders_per_assigned_customer,

    AVG(variable_margin)
        AS variable_margin_per_customer

FROM v_experiment_weekly

GROUP BY
    week_number,
    experiment_week,
    experiment_group

ORDER BY
    experiment_week,
    experiment_group
"""


# =========================================================
# 7. DATASET OVERVIEW
# =========================================================

def build_dataset_overview(con):

    tables = [
        "fact_orders",
        "fact_refunds",
        "fact_cancelled",
        "dim_customers",
        "dim_stores",
        "dim_riders",
        "dim_experiment",
        "dim_rider_cost",
        "dim_cost_config",
        "fact_store_nights"
    ]

    table_details = {}

    for table in tables:

        count = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        schema = con.execute(
            f"DESCRIBE {table}"
        ).df()

        table_details[table] = {

            "rows": int(count),

            "columns": len(schema),

            "schema": schema[
                ["column_name", "column_type"]
            ].to_dict(orient="records")
        }

    cleaning = con.execute("""
        SELECT metric, metric_value
        FROM cleaning_metadata
    """).fetchall()

    cleaning_summary = {
        metric: value
        for metric, value in cleaning
    }

    cost_config = con.execute("""
        SELECT *
        FROM dim_cost_config
    """).df().iloc[0].to_dict()

    overview = {

        "project": "Zippto Night Owl Intelligence",

        "analysis_start": "2026-08-03",

        "analysis_end": "2026-11-22",

        "launch_date": "2026-09-28",

        "total_weeks": 16,

        "post_launch_weeks": 8,

        "night_definition": "00:00–04:00 IST",

        "tables": table_details,

        "cleaning_summary": cleaning_summary,

        "cost_configuration": cost_config,

        "filters": {

            "cities": [
                "Bengaluru",
                "Gurugram",
                "Hyderabad",
                "Mumbai"
            ],

            "hour_bands": ["Day", "Night"],

            "weeks": list(range(9, 17)),

            "experiment_groups": [
                "control",
                "free_delivery"
            ]
        }
    }

    export_json(
        overview,
        "dataset_overview.json"
    )


# =========================================================
# 8. VALIDATION
# =========================================================

def validate_exports(
    con,
    orders,
    repeat,
    store_nights,
    daily
):

    print("\n" + "=" * 70)
    print("DASHBOARD DATA VALIDATION")
    print("=" * 70)

    checks = []

    def check(name, actual, expected, tolerance=0):

        passed = abs(actual - expected) <= tolerance

        checks.append({
            "check": name,
            "actual": float(actual),
            "expected": float(expected),
            "passed": bool(passed)
        })

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"{name}"
        )

        if not passed:

            raise AssertionError(
                f"{name}: "
                f"actual={actual}, "
                f"expected={expected}"
            )

    # Validate complete order coverage

    expected_orders = con.execute("""
        SELECT COUNT(*)
        FROM fact_orders
    """).fetchone()[0]

    check(
        "Total delivered orders",
        orders["orders"].sum(),
        expected_orders
    )

    # Validate post-launch orders

    post = orders[
        orders["is_post_launch"]
    ]

    expected_post = con.execute("""
        SELECT COUNT(*)
        FROM v_post_launch_orders
    """).fetchone()[0]

    check(
        "Post-launch delivered orders",
        post["orders"].sum(),
        expected_post
    )

    # Night orders and financial reconciliation

    night = post[
        post["hour_band"] == "Night"
    ]

    expected_night = con.execute("""
        SELECT COUNT(*)
        FROM v_night_orders
    """).fetchone()[0]

    check(
        "Post-launch night orders",
        night["orders"].sum(),
        expected_night
    )

    expected_margin = con.execute("""
        SELECT SUM(contribution_margin)
        FROM fact_store_nights
    """).fetchone()[0]

    check(
        "Night contribution margin",
        night["contribution_margin"].sum(),
        expected_margin,
        tolerance=0.01
    )

    # Fixed operating costs

    expected_fixed_cost = con.execute("""
        SELECT SUM(fixed_store_cost)
        FROM fact_store_nights
    """).fetchone()[0]

    check(
        "Night fixed operating costs",
        night["allocated_store_cost"].sum(),
        expected_fixed_cost,
        tolerance=0.01
    )

    check(
        "Store-night records",
        len(store_nights),
        896
    )

    # Daily aggregation reconciliation

    check(
        "Daily metrics order coverage",
        daily["orders"].sum(),
        expected_orders
    )

    # Repeat-rate validation

    baseline_repeat = repeat[

        (repeat["city"] == "All") &

        (repeat["store_id"] == "All") &

        (repeat["hour_band"] == "Night") &

        (repeat["week"] == "All") &

        (repeat["hour"] == "All") &

        (repeat["experiment_group"] == "All")
    ]

    if len(baseline_repeat) != 1:

        raise AssertionError(
            "Missing or duplicate baseline repeat record"
        )

    baseline_repeat = baseline_repeat.iloc[0]

    expected_repeat = con.execute("""
        WITH customer_counts AS (

            SELECT
                customer_id,
                COUNT(*) AS orders

            FROM v_night_orders

            GROUP BY customer_id
        )

        SELECT
            COUNT(*) AS active_customers,

            COUNT(*) FILTER (
                WHERE orders >= 2
            ) AS repeat_customers

        FROM customer_counts
    """).fetchone()

    check(
        "Night active customers",
        baseline_repeat["active_customers"],
        expected_repeat[0]
    )

    check(
        "Night repeat customers",
        baseline_repeat["repeat_customers"],
        expected_repeat[1]
    )

    check(
        "Night repeat rate",
        baseline_repeat["repeat_rate"],
        100 * expected_repeat[1] / expected_repeat[0],
        tolerance=0.000001
    )

    # Ensure repeat data contains no customer identifiers

    if "customer_id" in repeat.columns:

        raise AssertionError(
            "Customer identifiers found in public export"
        )

    # Export validation results

    pd.DataFrame(checks).to_csv(
        OUTPUT_DIR / "dashboard_validation.csv",
        index=False
    )

    print(f"\nAll {len(checks)} validation checks passed.")


# =========================================================
# MAIN EXECUTION
# =========================================================

def main():

    if not DB_PATH.exists():

        raise FileNotFoundError(DB_PATH)

    con = duckdb.connect(
        str(DB_PATH),
        read_only=True
    )

    # Keep memory usage reasonable on a laptop.
    con.execute("SET memory_limit = '2GB'")
    con.execute("SET threads = 2")

    try:

        print("=" * 70)
        print("ZIP PTO — DASHBOARD DATA PREPARATION")
        print("=" * 70)

        # The current export assumes that all night
        # fixed costs have been allocated to orders.

        unallocated = con.execute("""
            SELECT COUNT(*)
            FROM v_unallocated_night_cost
        """).fetchone()[0]

        if unallocated != 0:

            raise ValueError(
                "Unallocated night costs detected. "
                "Dashboard financial logic must be updated."
            )

        print("\nEXPORTING ANALYTICAL DATA\n")

        orders = export_parquet(
            con,
            ORDER_METRICS_QUERY,
            "order_metrics.parquet"
        )

        repeat = export_parquet(
            con,
            REPEAT_METRICS_QUERY,
            "repeat_metrics.parquet"
        )

        store_nights = export_parquet(
            con,
            STORE_NIGHTS_QUERY,
            "store_nights.parquet"
        )

        daily = export_parquet(
            con,
            DAILY_METRICS_QUERY,
            "daily_metrics.parquet"
        )

        export_parquet(
            con,
            STORE_DIRECTORY_QUERY,
            "store_directory.parquet"
        )

        export_parquet(
            con,
            EXPERIMENT_WEEKLY_QUERY,
            "experiment_weekly.parquet"
        )

        build_dataset_overview(con)

        validate_exports(
            con,
            orders,
            repeat,
            store_nights,
            daily
        )

        print("\n" + "=" * 70)
        print("DASHBOARD DATA PREPARATION COMPLETE")
        print("=" * 70)

    finally:

        con.close()


if __name__ == "__main__":
    main()