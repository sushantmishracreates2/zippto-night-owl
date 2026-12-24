from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DashboardFilters:

    city: str = "All"
    hour_band: str = "Night"
    week: str = "All"
    experiment_group: str = "All"
    store_id: str = "All"
    hour: str = "All"


def filter_orders(
    orders: pd.DataFrame,
    filters: DashboardFilters
):

    # Primary dashboard covers the eight weeks
    # following the Night Owl launch.

    df = orders.loc[
        orders["is_post_launch"]
    ].copy()

    mappings = {
        "city": filters.city,
        "hour_band": filters.hour_band,
        "experiment_group": filters.experiment_group,
        "store_id": filters.store_id
    }

    for column, value in mappings.items():

        if value != "All":

            df = df.loc[
                df[column] == value
            ]

    if filters.week != "All":

        df = df.loc[
            df["week_number"] == int(filters.week)
        ]

    if filters.hour != "All":

        df = df.loc[
            df["order_hour"] == int(filters.hour)
        ]

    return df


def get_repeat_metrics(
    repeat: pd.DataFrame,
    filters: DashboardFilters
):

    mask = (

        (repeat["city"] == filters.city)

        & (repeat["store_id"] == filters.store_id)

        & (repeat["hour_band"] == filters.hour_band)

        & (repeat["week"] == str(filters.week))

        & (repeat["hour"] == str(filters.hour))

        & (
            repeat["experiment_group"]
            == filters.experiment_group
        )
    )

    result = repeat.loc[mask]

    if len(result) > 1:

        raise ValueError(
            "Duplicate repeat-rate aggregate detected."
        )

    if result.empty:

        return {
            "active_customers": 0,
            "repeat_customers": 0,
            "repeat_rate": None
        }

    row = result.iloc[0]

    return {

        "active_customers":
            int(row["active_customers"]),

        "repeat_customers":
            int(row["repeat_customers"]),

        "repeat_rate":
            float(row["repeat_rate"])
    }


def safe_divide(numerator, denominator):

    if denominator == 0:
        return None

    return float(numerator / denominator)


def calculate_kpis(
    orders: pd.DataFrame,
    repeat: pd.DataFrame,
    filters: DashboardFilters
):

    df = filter_orders(orders, filters)

    total_orders = int(df["orders"].sum())

    gross_gmv = float(df["gross_gmv"].sum())

    net_gmv = float(df["net_gmv"].sum())

    margin = float(
        df["contribution_margin"].sum()
    )

    on_time_orders = int(
        df["on_time_orders"].sum()
    )

    repeat_metrics = get_repeat_metrics(
        repeat,
        filters
    )

    if (
        total_orders > 0
        and repeat_metrics["active_customers"] == 0
    ):

        raise ValueError(
            "Repeat-rate data missing for selected filters."
        )

    return {

        "orders": total_orders,

        "gross_gmv": gross_gmv,

        "net_gmv": net_gmv,

        "aov": safe_divide(
            gross_gmv,
            total_orders
        ),

        "total_margin": margin,

        "margin_per_order": safe_divide(
            margin,
            total_orders
        ),

        "on_time_pct": safe_divide(
            100 * on_time_orders,
            total_orders
        ),

        "refund_amount":
            float(df["refund_amount"].sum()),

        "refund_rate": safe_divide(
            100 * df["refund_amount"].sum(),
            gross_gmv
        ),

        "net_revenue":
            float(df["net_revenue"].sum()),

        "variable_margin":
            float(df["variable_margin"].sum()),

        "fixed_store_cost":
            float(df["allocated_store_cost"].sum()),

        "average_delivery_minutes": safe_divide(
            df["total_delivered_minutes"].sum(),
            total_orders
        ),

        **repeat_metrics
    }


def aggregate_metrics(
    df: pd.DataFrame,
    group_by
):

    if isinstance(group_by, str):
        group_by = [group_by]

    result = (

        df.groupby(
            group_by,
            as_index=False
        )

        .agg(
            orders=("orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            refund_amount=("refund_amount", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            variable_margin=("variable_margin", "sum"),
            fixed_store_cost=("allocated_store_cost", "sum"),
            total_margin=("contribution_margin", "sum"),
            on_time_orders=("on_time_orders", "sum")
        )
    )

    denominator = result["orders"].replace(
        0, float("nan")
    )

    result["aov"] = (
        result["gross_gmv"] / denominator
    )

    result["margin_per_order"] = (
        result["total_margin"] / denominator
    )

    result["on_time_pct"] = (
        100 * result["on_time_orders"] / denominator
    )

    return result