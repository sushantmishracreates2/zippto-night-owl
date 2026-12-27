import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from dashboard.strategy_engine import (
    prepare_strategy_baseline,
    simulate_strategy
)


forecast = pd.read_csv(
    ROOT / "reports/forecasting/daily_forecast.csv"
)

orders = pd.read_parquet(
    ROOT / "dashboard_data/order_metrics.parquet"
)

ledger = pd.read_parquet(
    ROOT / "dashboard_data/store_nights.parquet"
)


profile, stores = prepare_strategy_baseline(
    forecast,
    orders,
    ledger
)

baseline = simulate_strategy(
    profile,
    stores
)

assert np.isclose(
    baseline["projected_orders"],
    forecast["forecast_orders"].sum(),
    atol=0.01,
    rtol=0
)

assert np.isclose(
    baseline["contribution"],
    forecast["forecast_contribution"].sum(),
    atol=0.10,
    rtol=0
)

assert np.isclose(
    baseline["fixed_cost"],
    forecast["forecast_fixed_cost"].sum(),
    atol=0.01,
    rtol=0
)

shorter = simulate_strategy(
    profile,
    stores,
    operating_hours=2
)

assert (
    shorter["projected_orders"]
    <= baseline["projected_orders"]
)

assert np.isclose(
    shorter["fixed_cost"],
    baseline["fixed_cost"]
)

growth = simulate_strategy(
    profile,
    stores,
    demand_growth_pct=20
)

assert np.isclose(
    growth["projected_orders"],
    baseline["projected_orders"] * 1.2
)

closed = simulate_strategy(
    profile,
    stores,
    suspended_stores=stores["store_id"].tolist(),
    closure_savings_pct=100
)

assert closed["projected_orders"] == 0

assert np.isclose(
    closed["contribution"],
    0
)

no_savings = simulate_strategy(
    profile,
    stores,
    suspended_stores=stores["store_id"].tolist(),
    closure_savings_pct=0
)

assert np.isclose(
    no_savings["contribution"],
    -baseline["fixed_cost"]
)

print("All strategy engine validation checks PASSED.")