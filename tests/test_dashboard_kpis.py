from pathlib import Path
import sys
import math

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from dashboard.kpi_engine import (
    DashboardFilters,
    calculate_kpis
)


orders = pd.read_parquet(
    ROOT / "dashboard_data" / "order_metrics.parquet"
)

repeat = pd.read_parquet(
    ROOT / "dashboard_data" / "repeat_metrics.parquet"
)


def check(name, actual, expected, tolerance=0.01):

    assert actual is not None, (
        f"{name}: Missing value"
    )

    assert math.isclose(
        actual,
        expected,
        rel_tol=0,
        abs_tol=tolerance
    ), (
        f"{name}: Expected {expected}, got {actual}"
    )

    print(f"PASS | {name}: {actual}")


def main():

    print("=" * 65)
    print("DASHBOARD KPI VALIDATION")
    print("=" * 65)

    night = calculate_kpis(
        orders,
        repeat,
        DashboardFilters(hour_band="Night")
    )

    check("Night orders", night["orders"], 29343)

    check(
        "Night gross GMV",
        night["gross_gmv"],
        13940154.26
    )

    check(
        "Night net GMV",
        night["net_gmv"],
        13561155.98
    )

    check("Night AOV", night["aov"], 475.08)

    check(
        "Night margin per order",
        night["margin_per_order"],
        -21.52
    )

    check(
        "Night repeat rate",
        night["repeat_rate"],
        85.71587868
    )

    check(
        "Night on-time percentage",
        night["on_time_pct"],
        80.31
    )

    day = calculate_kpis(
        orders,
        repeat,
        DashboardFilters(hour_band="Day")
    )

    check("Day orders", day["orders"], 144383)

    check("Day AOV", day["aov"], 575.30)

    check(
        "Day margin per order",
        day["margin_per_order"],
        97.17
    )

    check(
        "Day on-time percentage",
        day["on_time_pct"],
        66.58
    )

    cities = {

        "Bengaluru": (10070, -1.77),

        "Mumbai": (8973, -9.41),

        "Gurugram": (5239, -50.65),

        "Hyderabad": (5061, -52.14)
    }

    for city, expected in cities.items():

        result = calculate_kpis(
            orders,
            repeat,
            DashboardFilters(
                city=city,
                hour_band="Night"
            )
        )

        check(
            f"{city} orders",
            result["orders"],
            expected[0]
        )

        check(
            f"{city} margin/order",
            result["margin_per_order"],
            expected[1]
        )

    for group, expected in [

        ("control", 13589),

        ("free_delivery", 15754)

    ]:

        result = calculate_kpis(
            orders,
            repeat,
            DashboardFilters(
                hour_band="Night",
                experiment_group=group
            )
        )

        check(
            f"{group} night orders",
            result["orders"],
            expected
        )

    print("\nAll 21 KPI validation checks passed.")


if __name__ == "__main__":
    main()