
from pathlib import Path
import duckdb
import math
import json

ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"

SQL_PATH = ROOT / "sql" / "unit_economics.sql"

REPORTS = ROOT / "reports" / "unit_economics"

REPORTS.mkdir(parents=True, exist_ok=True)

if not DB_PATH.exists():
    raise FileNotFoundError(DB_PATH)

conn = duckdb.connect(str(DB_PATH))


def scalar(query):
    return conn.execute(query).fetchone()[0]


def close_enough(a, b):
    return math.isclose(
        float(a),
        float(b),
        rel_tol=0,
        abs_tol=0.01
    )


try:

    print("\n===== UNIT ECONOMICS MODEL =====")

    conn.execute("BEGIN TRANSACTION")

    # Execute financial SQL model
    conn.execute(
        SQL_PATH.read_text(encoding="utf-8")
    )

    print("Financial tables and views created.")

    # ==============================================
    # 1. VALIDATE ORDER-LEVEL COVERAGE
    # ==============================================

    total_orders = scalar("""
        SELECT COUNT(*) FROM fact_orders
    """)

    economics_orders = scalar("""
        SELECT COUNT(*) FROM v_order_economics
    """)

    margin_orders = scalar("""
        SELECT COUNT(*) FROM v_order_margin
    """)

    unique_margin_orders = scalar("""
        SELECT COUNT(DISTINCT order_id)
        FROM v_order_margin
    """)

    assert (
        total_orders
        == economics_orders
        == margin_orders
        == unique_margin_orders
    ), "Order coverage mismatch"

    missing_costs = scalar("""
        SELECT COUNT(*)
        FROM v_order_margin
        WHERE contribution_margin IS NULL
           OR rider_cost IS NULL
           OR allocated_store_cost IS NULL
    """)

    assert missing_costs == 0

    print("Order-level coverage: PASSED")

    # ==============================================
    # 2. VALIDATE STORE-NIGHT COVERAGE
    # ==============================================

    enabled_stores = scalar("""
        SELECT COUNT(*)
        FROM dim_stores
        WHERE night_enabled = TRUE
    """)

    expected_nights = enabled_stores * 56

    actual_nights = scalar("""
        SELECT COUNT(*)
        FROM fact_store_nights
    """)

    assert actual_nights == expected_nights

    unique_store_nights = scalar("""
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT store_id, night_date
            FROM fact_store_nights
        )
    """)

    assert unique_store_nights == actual_nights

    ledger_orders = scalar("""
        SELECT SUM(night_orders)
        FROM fact_store_nights
    """)

    actual_night_orders = scalar("""
        SELECT COUNT(*)
        FROM v_night_orders
    """)

    assert ledger_orders == actual_night_orders

    print("Store-night coverage: PASSED")

    # ==============================================
    # 3. VALIDATE FIXED COST ACCOUNTING
    # ==============================================

    fixed_cost_per_night = scalar("""
        SELECT night_store_cost_per_store_per_night_inr
        FROM dim_cost_config
    """)

    expected_fixed_cost = (
        expected_nights * fixed_cost_per_night
    )

    ledger_fixed_cost = scalar("""
        SELECT SUM(fixed_store_cost)
        FROM fact_store_nights
    """)

    allocated_cost = scalar("""
        SELECT SUM(allocated_store_cost)
        FROM v_order_margin
        WHERE is_post_launch AND is_night
    """)

    unallocated_cost = scalar("""
        SELECT COALESCE(SUM(unallocated_cost), 0)
        FROM v_unallocated_night_cost
    """)

    assert close_enough(
        expected_fixed_cost,
        ledger_fixed_cost
    )

    assert close_enough(
        allocated_cost + unallocated_cost,
        ledger_fixed_cost
    )

    print("Fixed-cost reconciliation: PASSED")

    # ==============================================
    # 4. VALIDATE CONTRIBUTION MARGIN
    # ==============================================

    ledger_margin = scalar("""
        SELECT SUM(contribution_margin)
        FROM fact_store_nights
    """)

    order_margin = scalar("""
        SELECT SUM(contribution_margin)
        FROM v_order_margin
        WHERE is_post_launch AND is_night
    """)

    city_margin = scalar("""
        SELECT SUM(total_contribution_margin)
        FROM v_city_economics
        WHERE hour_band = 'Night'
    """)

    assert close_enough(
        ledger_margin,
        order_margin - unallocated_cost
    )

    assert close_enough(
        ledger_margin,
        city_margin
    )

    print("Contribution margin reconciliation: PASSED")

    conn.execute("COMMIT")

    # ==============================================
    # 5. OVERALL NIGHT VS DAY ECONOMICS
    # ==============================================

    overall = conn.execute("""
        SELECT

            hour_band,

            SUM(orders) AS orders,

            ROUND(SUM(gross_gmv), 2)
                AS gross_gmv,

            ROUND(SUM(net_gmv), 2)
                AS net_gmv,

            ROUND(SUM(net_revenue), 2)
                AS net_revenue,

            ROUND(SUM(rider_cost), 2)
                AS rider_cost,

            ROUND(SUM(packaging_cost), 2)
                AS packaging_cost,

            ROUND(SUM(total_store_cost), 2)
                AS store_cost,

            ROUND(SUM(total_operating_cost), 2)
                AS total_operating_cost,

            ROUND(SUM(total_contribution_margin), 2)
                AS total_margin,

            ROUND(
                SUM(total_contribution_margin)
                / NULLIF(SUM(orders), 0),
                2
            ) AS margin_per_order

        FROM v_city_economics

        GROUP BY hour_band

        ORDER BY hour_band
    """).df()

    print("\n===== NIGHT VS DAY ECONOMICS =====")
    print(overall.T.to_string())

    overall.to_csv(
        REPORTS / "overall_economics.csv",
        index=False
    )

    # ==============================================
    # 6. CITY-WISE ECONOMICS
    # ==============================================

    city = conn.execute("""
        SELECT

            city,
            hour_band,
            orders,

            ROUND(net_revenue, 2)
                AS net_revenue,

            ROUND(total_operating_cost, 2)
                AS total_cost,

            ROUND(total_contribution_margin, 2)
                AS total_margin,

            ROUND(contribution_margin_per_order, 2)
                AS margin_per_order

        FROM v_city_economics

        ORDER BY
            hour_band,
            contribution_margin_per_order
    """).df()

    print("\n===== CITY-WISE ECONOMICS =====")
    print(city.to_string(index=False))

    city.to_csv(
        REPORTS / "city_economics.csv",
        index=False
    )

    # ==============================================
    # 7. STORE-NIGHT ANALYSIS
    # ==============================================

    store_nights = conn.execute("""
        SELECT

            city,

            COUNT(*) AS store_nights,

            COUNT(*) FILTER (
                WHERE night_orders = 0
            ) AS zero_order_nights,

            ROUND(AVG(night_orders), 2)
                AS avg_orders_per_night,

            COUNT(*) FILTER (
                WHERE contribution_margin > 0
            ) AS profitable_nights,

            COUNT(*) FILTER (
                WHERE contribution_margin < 0
            ) AS loss_making_nights,

            ROUND(SUM(contribution_margin), 2)
                AS total_margin

        FROM fact_store_nights

        GROUP BY city

        ORDER BY total_margin
    """).df()

    print("\n===== STORE-NIGHT PERFORMANCE =====")
    print(store_nights.to_string(index=False))

    store_nights.to_csv(
        REPORTS / "store_night_performance.csv",
        index=False
    )

    # ==============================================
    # 8. HOURLY ECONOMICS
    # ==============================================

    hourly = conn.execute("""
        SELECT

            order_hour,

            hour_band,

            SUM(orders) AS orders,

            ROUND(SUM(net_revenue), 2)
                AS net_revenue,

            ROUND(SUM(rider_cost), 2)
                AS rider_cost,

            ROUND(SUM(packaging_cost), 2)
                AS packaging_cost,

            ROUND(SUM(allocated_store_cost), 2)
                AS allocated_store_cost,

            ROUND(
                SUM(allocated_contribution_margin), 2
            ) AS allocated_margin,

            ROUND(
                SUM(allocated_contribution_margin)
                / NULLIF(SUM(orders), 0),
                2
            ) AS allocated_margin_per_order

        FROM v_hourly_economics

        GROUP BY order_hour, hour_band

        ORDER BY order_hour
    """).df()

    print("\n===== HOURLY ECONOMICS =====")
    print(hourly.to_string(index=False))

    hourly.to_csv(
        REPORTS / "hourly_economics.csv",
        index=False
    )

    # ==============================================
    # 9. FIXED COST SUMMARY
    # ==============================================

    zero_nights = scalar("""
        SELECT COUNT(*)
        FROM v_unallocated_night_cost
    """)

    summary = {
        "night_enabled_stores": enabled_stores,
        "total_store_nights": actual_nights,
        "zero_order_store_nights": zero_nights,
        "total_fixed_store_cost": round(
            ledger_fixed_cost, 2
        ),
        "allocated_store_cost": round(
            allocated_cost, 2
        ),
        "unallocated_store_cost": round(
            unallocated_cost, 2
        ),
        "total_night_orders": actual_night_orders,
        "total_night_margin": round(
            ledger_margin, 2
        ),
        "night_margin_per_order": round(
            ledger_margin / actual_night_orders, 2
        )
    }

    with open(
        REPORTS / "financial_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)

    print("\n===== FINANCIAL SUMMARY =====")
    print(json.dumps(summary, indent=4))

    print("\nAll financial validations passed.")
    print("Unit economics analysis completed.")

except Exception:

    try:
        conn.execute("ROLLBACK")
    except duckdb.Error:
        pass

    raise

finally:

    conn.close()
