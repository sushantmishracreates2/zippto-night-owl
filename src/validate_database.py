from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"


def main():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    con = duckdb.connect(
        str(DB_PATH),
        read_only=True
    )

    try:
        print("=" * 75)
        print("DASHBOARD SOURCE INSPECTION")
        print("=" * 75)

        print("\nDATABASE OBJECTS")

        objects = con.execute("""
            SELECT
                table_name,
                table_type
            FROM information_schema.tables
            WHERE table_schema = 'main'
            ORDER BY table_type, table_name
        """).df()

        print(objects.to_string(index=False))

        required_objects = [
            "fact_orders",
            "fact_store_nights",
            "dim_customers",
            "dim_stores",
            "dim_experiment",
            "dim_cost_config",
            "v_order_margin",
            "v_city_economics",
            "v_hourly_economics",
            "v_experiment_customers",
            "v_experiment_weekly",
            "v_unallocated_night_cost",
            "cleaning_metadata"
        ]

        available = set(objects["table_name"])

        print("\nREQUIRED SOURCE VALIDATION")

        for name in required_objects:

            if name not in available:
                print(f"{name}: MISSING")
                continue

            count = con.execute(
                f"SELECT COUNT(*) FROM {name}"
            ).fetchone()[0]

            print(f"{name}: {count:,} rows")

        inspect_objects = [
            "v_order_margin",
            "fact_store_nights",
            "v_experiment_customers",
            "v_experiment_weekly"
        ]

        for name in inspect_objects:

            if name not in available:
                continue

            print(f"\nSCHEMA: {name}")

            schema = con.execute(
                f"DESCRIBE {name}"
            ).df()

            print(
                schema[
                    ["column_name", "column_type"]
                ].to_string(index=False)
            )

        print("\nAVAILABLE FILTER VALUES")

        filters = con.execute("""
            SELECT
                LIST(DISTINCT city ORDER BY city)
                    AS cities,

                LIST(DISTINCT hour_band ORDER BY hour_band)
                    AS hour_bands,

                LIST(DISTINCT week_number ORDER BY week_number)
                    AS weeks,

                LIST(
                    DISTINCT experiment_group
                    ORDER BY experiment_group
                ) AS experiment_groups

            FROM fact_orders

            WHERE is_post_launch = TRUE
        """).df()

        print(filters.to_string(index=False))

        print("\nBASELINE FINANCIAL VALIDATION")

        if "v_order_margin" in available:

            baseline = con.execute("""
                SELECT
                    hour_band,

                    COUNT(*) AS orders,

                    ROUND(SUM(gmv), 2) AS gross_gmv,

                    ROUND(SUM(net_gmv), 2) AS net_gmv,

                    ROUND(AVG(gmv), 2) AS aov,

                    ROUND(
                        SUM(contribution_margin),
                        2
                    ) AS allocated_margin,

                    ROUND(
                        AVG(contribution_margin),
                        2
                    ) AS allocated_margin_per_order,

                    ROUND(
                        100.0 *
                        COUNT(*) FILTER (
                            WHERE is_on_time = TRUE
                        ) / COUNT(*),
                        2
                    ) AS on_time_pct

                FROM v_order_margin

                WHERE is_post_launch = TRUE

                GROUP BY hour_band

                ORDER BY hour_band
            """).df()

            print(baseline.to_string(index=False))

        print("\nINSPECTION COMPLETED")

    finally:
        con.close()


if __name__ == "__main__":
    main()