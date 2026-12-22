
from pathlib import Path
import duckdb
import json

# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent.parent

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

DB_PATH = PROCESSED / "zippto.duckdb"

TABLES = [
    "fact_orders",
    "fact_refunds",
    "fact_cancelled",
    "dim_customers",
    "dim_stores",
    "dim_riders",
    "dim_experiment",
    "dim_rider_cost"
]

print("\n===== DATABASE CREATION =====")

# ==================================================
# 2. CONNECT TO DUCKDB
# ==================================================

conn = duckdb.connect(str(DB_PATH))

# ==================================================
# 3. IMPORT CLEANED PARQUET FILES
# ==================================================

try:

    conn.execute("BEGIN TRANSACTION")

    for table in TABLES:

        parquet_path = PROCESSED / f"{table}.parquet"

        if not parquet_path.exists():
            raise FileNotFoundError(parquet_path)

        conn.execute(
            f"""
            CREATE OR REPLACE TABLE {table} AS
            SELECT *
            FROM read_parquet(?)
            """,
            [str(parquet_path)]
        )

        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"Created {table}: {count:,} rows")

    # ==============================================
    # 4. CREATE FINANCIAL CONFIGURATION TABLE
    # ==============================================

    with open(
        RAW / "cost_sheet.json",
        encoding="utf-8"
    ) as file:

        costs = json.load(file)

    conn.execute("""
        CREATE OR REPLACE TABLE dim_cost_config (
            gross_margin_on_goods DOUBLE,
            packaging_cost_per_order DOUBLE,
            night_store_cost_per_store_per_night_inr DOUBLE
        )
    """)

    conn.execute(
        """
        INSERT INTO dim_cost_config
        VALUES (?, ?, ?)
        """,
        [
            costs["gross_margin_on_goods"],
            costs["packaging_cost_per_order"],
            costs[
                "night_store_cost_per_store_per_night_inr"
            ]
        ]
    )

    print("Created dim_cost_config")

    # ==============================================
    # 5. IMPORT DATA CLEANING METADATA
    # ==============================================

    with open(
        REPORTS / "cleaning_summary.json",
        encoding="utf-8"
    ) as file:

        summary = json.load(file)

    conn.execute("""
        CREATE OR REPLACE TABLE cleaning_metadata (
            metric VARCHAR PRIMARY KEY,
            metric_value DOUBLE
        )
    """)

    conn.executemany(
        """
        INSERT INTO cleaning_metadata
        VALUES (?, ?)
        """,
        list(summary.items())
    )

    print("Created cleaning_metadata")

    # ==============================================
    # 6. CREATE ANALYTICAL VIEWS
    # ==============================================

    conn.execute("""
        CREATE OR REPLACE VIEW v_post_launch_orders AS

        SELECT *
        FROM fact_orders
        WHERE is_post_launch = TRUE
    """)

    conn.execute("""
        CREATE OR REPLACE VIEW v_night_orders AS

        SELECT *
        FROM v_post_launch_orders
        WHERE is_night = TRUE
    """)

    conn.execute("""
        CREATE OR REPLACE VIEW v_day_orders AS

        SELECT *
        FROM v_post_launch_orders
        WHERE is_night = FALSE
    """)

    print("Created analytical views")

    # ==============================================
    # 7. DATABASE VALIDATION
    # ==============================================

    delivered_count = conn.execute("""
        SELECT COUNT(*)
        FROM fact_orders
    """).fetchone()[0]

    unique_orders = conn.execute("""
        SELECT COUNT(DISTINCT order_id)
        FROM fact_orders
    """).fetchone()[0]

    assert delivered_count == unique_orders

    assert delivered_count == summary[
        "clean_delivered_orders"
    ]

    # Check all dimension references
    relationships = [
        ("dim_customers", "customer_id"),
        ("dim_stores", "store_id"),
        ("dim_riders", "rider_id"),
        ("dim_experiment", "customer_id")
    ]

    for table, key in relationships:

        orphan_count = conn.execute(f"""
            SELECT COUNT(*)
            FROM fact_orders o

            LEFT JOIN {table} d
                ON o.{key} = d.{key}

            WHERE d.{key} IS NULL
        """).fetchone()[0]

        assert orphan_count == 0, (
            f"Invalid references in {table}"
        )

    # Check refund reconciliation
    order_refunds = conn.execute("""
        SELECT SUM(refund_amount)
        FROM fact_orders
    """).fetchone()[0]

    refund_total = conn.execute("""
        SELECT SUM(refund_amount)
        FROM fact_refunds
    """).fetchone()[0]

    assert abs(order_refunds - refund_total) < 0.01

    # Check that views partition post-launch orders
    post_launch_count = conn.execute("""
        SELECT COUNT(*)
        FROM v_post_launch_orders
    """).fetchone()[0]

    night_count = conn.execute("""
        SELECT COUNT(*)
        FROM v_night_orders
    """).fetchone()[0]

    day_count = conn.execute("""
        SELECT COUNT(*)
        FROM v_day_orders
    """).fetchone()[0]

    assert post_launch_count == night_count + day_count

    conn.execute("COMMIT")

    print("\nAll database validation checks passed.")

    # ==============================================
    # 8. DISPLAY DATABASE INVENTORY
    # ==============================================

    print("\n===== DATABASE INVENTORY =====")

    print(
        conn.execute("SHOW TABLES").df()
        .to_string(index=False)
    )

    print("\n===== FACT ORDERS SCHEMA =====")

    print(
        conn.execute("DESCRIBE fact_orders").df()
        .to_string(index=False)
    )

    print("\n===== DATABASE VERIFICATION =====")

    print(f"Delivered orders: {delivered_count:,}")
    print(f"Unique order IDs: {unique_orders:,}")
    print(f"Total refunds: INR {refund_total:,.2f}")
    print(f"Post-launch orders: {post_launch_count:,}")
    print(f"Post-launch night orders: {night_count:,}")
    print(f"Post-launch day orders: {day_count:,}")

except Exception:

    # Undo incomplete database changes if a
    # transaction is still active.
    try:
        conn.execute("ROLLBACK")
    except duckdb.Error:
        pass

    raise

finally:

    conn.close()

print(f"\nDatabase location: {DB_PATH}")
print("Database creation completed successfully.")
