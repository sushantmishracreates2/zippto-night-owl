import numpy as np
import pandas as pd


def prepare_strategy_baseline(forecast, orders, store_nights):

    forecast_city = (
        forecast.groupby("city", as_index=False)
        .agg(
            forecast_orders=("forecast_orders", "sum"),
            forecast_variable_margin=(
                "forecast_variable_margin", "sum"
            ),
            forecast_fixed_cost=(
                "forecast_fixed_cost", "sum"
            )
        )
    )

    night = orders.loc[
        (orders["hour_band"] == "Night")
        & (orders["week_number"].between(9, 16))
    ].copy()

    profile = (
        night.groupby(
            ["city", "store_id", "order_hour"],
            as_index=False
        )
        .agg(
            historical_orders=("orders", "sum"),
            historical_revenue=("net_revenue", "sum"),
            historical_rider_cost=("rider_cost", "sum"),
            historical_packaging_cost=(
                "packaging_cost", "sum"
            )
        )
    )

    profile["historical_variable_margin"] = (
        profile["historical_revenue"]
        - profile["historical_rider_cost"]
        - profile["historical_packaging_cost"]
    )

    profile["city_historical_orders"] = (
        profile.groupby("city")["historical_orders"]
        .transform("sum")
    )

    profile = profile.merge(
        forecast_city,
        on="city",
        validate="many_to_one"
    )

    profile["baseline_orders"] = (
        profile["forecast_orders"]
        * profile["historical_orders"]
        / profile["city_historical_orders"]
    )

    profile["unit_variable_margin"] = (
        profile["historical_variable_margin"]
        / profile["historical_orders"].replace(0, np.nan)
    )

    profile["baseline_variable_margin"] = (
        profile["baseline_orders"]
        * profile["unit_variable_margin"]
    )

    stores = (
        store_nights.groupby(
            ["city", "store_id"],
            as_index=False
        )
        .agg(
            historical_orders=("night_orders", "sum"),
            historical_fixed_cost=(
                "fixed_store_cost", "sum"
            ),
            historical_margin=(
                "contribution_margin", "sum"
            )
        )
    )

    stores["city_fixed_cost"] = (
        stores.groupby("city")["historical_fixed_cost"]
        .transform("sum")
    )

    stores = stores.merge(
        forecast_city,
        on="city",
        validate="many_to_one"
    )

    stores["baseline_fixed_cost"] = (
        stores["forecast_fixed_cost"]
        * stores["historical_fixed_cost"]
        / stores["city_fixed_cost"]
    )

    return profile, stores


def simulate_strategy(
    profile,
    stores,
    name="Business as usual",
    operating_hours=4,
    suspended_stores=None,
    closure_savings_pct=0,
    shorter_hours_savings_pct=0,
    demand_growth_pct=0,
    extra_contribution=0
):

    suspended_stores = suspended_stores or []

    retained = profile.loc[
        (~profile["store_id"].isin(suspended_stores))
        & (profile["order_hour"] < operating_hours)
    ].copy()

    retained["projected_orders"] = (
        retained["baseline_orders"]
        * (1 + demand_growth_pct / 100)
    )

    retained["projected_variable_margin"] = (
        retained["projected_orders"]
        * (
            retained["unit_variable_margin"]
            + extra_contribution
        )
    )

    cost_ledger = stores.copy()

    closed = cost_ledger["store_id"].isin(
        suspended_stores
    )

    cost_ledger["projected_fixed_cost"] = (
        cost_ledger["baseline_fixed_cost"]
    )

    # Closed stores may retain unavoidable costs.
    cost_ledger.loc[
        closed, "projected_fixed_cost"
    ] *= (1 - closure_savings_pct / 100)

    # Shorter-hours savings apply only to active stores.
    if operating_hours < 4:

        cost_ledger.loc[
            ~closed, "projected_fixed_cost"
        ] *= (1 - shorter_hours_savings_pct / 100)

    projected_orders = retained[
        "projected_orders"
    ].sum()

    variable_margin = retained[
        "projected_variable_margin"
    ].sum()

    fixed_cost = cost_ledger[
        "projected_fixed_cost"
    ].sum()

    contribution = variable_margin - fixed_cost

    baseline_orders = profile[
        "baseline_orders"
    ].sum()

    baseline_fixed = stores[
        "baseline_fixed_cost"
    ].sum()

    baseline_margin = (
        profile["baseline_variable_margin"].sum()
        - baseline_fixed
    )

    return {
        "strategy": name,
        "operating_hours": operating_hours,
        "active_stores": int((~closed).sum()),
        "projected_orders": projected_orders,
        "demand_retained_pct": (
            projected_orders / baseline_orders * 100
            if baseline_orders > 0 else 0
        ),
        "variable_margin": variable_margin,
        "fixed_cost": fixed_cost,
        "fixed_cost_savings": baseline_fixed - fixed_cost,
        "contribution": contribution,
        "margin_per_order": (
            contribution / projected_orders
            if projected_orders > 0 else np.nan
        ),
        "improvement": contribution - baseline_margin
    }