import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from statsmodels.tsa.holtwinters import SimpleExpSmoothing


# =========================================================
# CONFIGURATION
# =========================================================

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"

OUTPUT_DIR = ROOT / "reports" / "forecasting"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FORECAST_DAYS = 28

VALIDATION_WINDOWS = [35, 42, 49]

MODELS = [
    "Seasonal Naive",
    "Exponential Smoothing",
    "Trend + Weekly Seasonality"
]


# =========================================================
# LOAD HISTORICAL DATA
# =========================================================

def load_history():

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        df = con.execute("""
            SELECT
                city,
                CAST(night_date AS DATE) AS date,
                SUM(night_orders) AS orders,
                SUM(net_revenue) AS revenue,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging_cost,
                SUM(variable_margin) AS variable_margin,
                SUM(fixed_store_cost) AS fixed_cost,
                SUM(contribution_margin) AS contribution
            FROM fact_store_nights
            GROUP BY city, night_date
            ORDER BY city, night_date
        """).df()

    df["date"] = pd.to_datetime(df["date"])

    df["orders"] = df["orders"].astype(int)

    return df


# =========================================================
# MODEL 1: SEASONAL NAIVE
# =========================================================

def seasonal_naive(values, horizon):

    values = np.asarray(values, dtype=float)

    last_week = values[-7:]

    return np.resize(last_week, horizon)


# =========================================================
# MODEL 2: EXPONENTIAL SMOOTHING
# =========================================================

def exponential_smoothing(values, horizon):

    model = SimpleExpSmoothing(
        np.asarray(values, dtype=float),
        initialization_method="estimated"
    )

    fitted = model.fit(optimized=True)

    return np.asarray(
        fitted.forecast(horizon)
    )


# =========================================================
# MODEL 3: TREND + WEEKLY SEASONALITY
# =========================================================

def design_matrix(dates, time_index):

    weekdays = pd.DatetimeIndex(dates).dayofweek

    columns = [
        np.ones(len(dates)),
        np.asarray(time_index, dtype=float)
    ]

    # Monday is the reference weekday.
    for weekday in range(1, 7):

        columns.append(
            (weekdays == weekday).astype(float)
        )

    return np.column_stack(columns)


def trend_seasonality(values, dates, horizon):

    n = len(values)

    X_train = design_matrix(
        dates,
        np.arange(n)
    )

    coefficients = np.linalg.lstsq(
        X_train,
        np.asarray(values, dtype=float),
        rcond=None
    )[0]

    future_dates = pd.date_range(
        start=pd.Timestamp(dates[-1])
        + pd.Timedelta(days=1),
        periods=horizon,
        freq="D"
    )

    X_future = design_matrix(
        future_dates,
        np.arange(n, n + horizon)
    )

    return X_future @ coefficients


# =========================================================
# COMMON FORECAST INTERFACE
# =========================================================

def forecast(model_name, values, dates, horizon):

    if model_name == "Seasonal Naive":

        predictions = seasonal_naive(
            values,
            horizon
        )

    elif model_name == "Exponential Smoothing":

        predictions = exponential_smoothing(
            values,
            horizon
        )

    elif model_name == "Trend + Weekly Seasonality":

        predictions = trend_seasonality(
            values,
            dates,
            horizon
        )

    else:

        raise ValueError(
            f"Unknown model: {model_name}"
        )

    # Negative order forecasts are not meaningful.
    return np.maximum(predictions, 0)


# =========================================================
# EVALUATION METRICS
# =========================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(np.mean(errors ** 2))

    denominator = np.abs(actual).sum()

    wape = (
        100 * np.abs(errors).sum() / denominator
        if denominator > 0
        else np.nan
    )

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "wape": float(wape)
    }


# =========================================================
# EXPANDING-WINDOW BACKTESTING
# =========================================================

def backtest(city_df):

    values = city_df["orders"].to_numpy()

    dates = city_df["date"].tolist()

    city = city_df["city"].iloc[0]

    records = []

    for model_name in MODELS:

        for fold, train_size in enumerate(
            VALIDATION_WINDOWS,
            start=1
        ):

            test_end = train_size + 7

            train_values = values[:train_size]

            train_dates = dates[:train_size]

            actual = values[train_size:test_end]

            predicted = forecast(
                model_name,
                train_values,
                train_dates,
                horizon=7
            )

            for step, (y, yhat) in enumerate(
                zip(actual, predicted),
                start=1
            ):

                records.append({

                    "city": city,

                    "model": model_name,

                    "fold": fold,

                    "horizon_day": step,

                    "date": dates[
                        train_size + step - 1
                    ],

                    "actual": float(y),

                    "predicted": float(yhat),

                    "error": float(y - yhat)

                })

    return pd.DataFrame(records)


# =========================================================
# MODEL SELECTION
# =========================================================

def select_models(backtest_df):

    results = []

    for (city, model), group in backtest_df.groupby(
        ["city", "model"]
    ):

        metrics = calculate_metrics(
            group["actual"],
            group["predicted"]
        )

        results.append({

            "city": city,

            "model": model,

            "validation_observations": len(group),

            **metrics

        })

    results = pd.DataFrame(results)

    results = results.sort_values(
        ["city", "wape", "mae"]
    )

    best = (

        results.groupby(
            "city",
            as_index=False
        )

        .head(1)

        .reset_index(drop=True)

    )

    return results, best


# =========================================================
# FINANCIAL ASSUMPTIONS
# =========================================================

def calculate_financial_assumptions(city_df):

    orders = city_df["orders"].sum()

    if orders <= 0:

        raise ValueError(
            "Cannot estimate unit economics "
            "without historical orders."
        )

    return {

        "revenue_per_order":
            city_df["revenue"].sum() / orders,

        "rider_cost_per_order":
            city_df["rider_cost"].sum() / orders,

        "packaging_cost_per_order":
            city_df["packaging_cost"].sum() / orders,

        "variable_margin_per_order":
            city_df["variable_margin"].sum() / orders,

        "fixed_cost_per_day":
            city_df["fixed_cost"].mean()

    }


# =========================================================
# GENERATE FINAL FORECAST
# =========================================================

def generate_forecasts(
    history,
    backtest_df,
    best_models
):

    records = []

    for _, selected in best_models.iterrows():

        city = selected["city"]

        model = selected["model"]

        city_df = history.loc[
            history["city"] == city
        ].sort_values("date")

        predictions = forecast(
            model,
            city_df["orders"].to_numpy(),
            city_df["date"].tolist(),
            FORECAST_DAYS
        )

        future_dates = pd.date_range(

            city_df["date"].max()
            + pd.Timedelta(days=1),

            periods=FORECAST_DAYS,

            freq="D"

        )

        errors = backtest_df.loc[

            (backtest_df["city"] == city)

            & (backtest_df["model"] == model),

            "error"

        ].to_numpy()

        # Empirical error-based uncertainty scenarios.
        # These are not calibrated 95% prediction intervals.

        lower_error = np.quantile(errors, 0.10)

        upper_error = np.quantile(errors, 0.90)

        assumptions = calculate_financial_assumptions(
            city_df
        )

        for step, (date, predicted) in enumerate(

            zip(future_dates, predictions),

            start=1

        ):

            predicted = float(predicted)

            lower = max(
                0,
                min(predicted, predicted + lower_error)
            )

            upper = max(
                predicted,
                predicted + upper_error
            )

            revenue = (

                predicted
                * assumptions["revenue_per_order"]

            )

            rider_cost = (

                predicted
                * assumptions["rider_cost_per_order"]

            )

            packaging_cost = (

                predicted
                * assumptions["packaging_cost_per_order"]

            )

            variable_margin = (

                revenue
                - rider_cost
                - packaging_cost

            )

            fixed_cost = assumptions[
                "fixed_cost_per_day"
            ]

            contribution = (
                variable_margin - fixed_cost
            )

            records.append({

                "city": city,

                "date": date,

                "forecast_week": (step - 1) // 7 + 1,

                "model": model,

                "forecast_orders": predicted,

                "lower_orders": lower,

                "upper_orders": upper,

                "forecast_revenue": revenue,

                "forecast_rider_cost": rider_cost,

                "forecast_packaging_cost": packaging_cost,

                "forecast_variable_margin": variable_margin,

                "forecast_fixed_cost": fixed_cost,

                "forecast_contribution": contribution,

                **assumptions

            })

    return pd.DataFrame(records)


# =========================================================
# WEEKLY AGGREGATION
# =========================================================

def create_weekly_forecast(daily):

    columns = [

        "forecast_orders",

        "lower_orders",

        "upper_orders",

        "forecast_revenue",

        "forecast_rider_cost",

        "forecast_packaging_cost",

        "forecast_variable_margin",

        "forecast_fixed_cost",

        "forecast_contribution"

    ]

    weekly = (

        daily.groupby(

            ["city", "forecast_week"],

            as_index=False

        )[columns]

        .sum()

    )

    weekly["margin_per_order"] = (

        weekly["forecast_contribution"]

        / weekly["forecast_orders"].replace(0, np.nan)

    )

    return weekly


# =========================================================
# VALIDATION
# =========================================================

def validate(history, backtests, daily, weekly):

    checks = []

    def check(name, condition):

        condition = bool(condition)

        checks.append({

            "check": name,

            "passed": condition

        })

        if not condition:

            raise AssertionError(name)

    check(

        "Four cities available",

        history["city"].nunique() == 4

    )

    check(

        "56 historical days per city",

        history.groupby("city").size().eq(56).all()

    )

    check(

        "Historical city-date records are unique",

        not history.duplicated(["city", "date"]).any()

    )

    check(

        "Historical dates are consecutive",

        all(

            group["date"].sort_values().diff()

            .dropna().eq(pd.Timedelta(days=1)).all()

            for _, group in history.groupby("city")

        )

    )

    check(

        "Historical night orders reconcile",

        history["orders"].sum() == 29343

    )

    check(

        "Historical contribution reconciles",

        np.isclose(

            history["contribution"].sum(),

            -631513.43,

            atol=0.05,

            rtol=0

        )

    )

    check(

        "All model validation folds completed",

        len(backtests) == 4 * 3 * 3 * 7

    )

    check(

        "28 forecast days per city",

        daily.groupby("city").size().eq(28).all()

    )

    check(

        "Forecast begins after historical period",

        daily["date"].min()

        == history["date"].max() + pd.Timedelta(days=1)

    )

    check(

        "No negative forecast orders",

        daily["forecast_orders"].ge(0).all()

    )

    check(

        "Forecast uncertainty bounds ordered correctly",

        (

            (daily["lower_orders"] <= daily["forecast_orders"])

            & (daily["forecast_orders"] <= daily["upper_orders"])

        ).all()

    )

    check(

        "Financial forecast reconciles",

        np.allclose(

            daily["forecast_revenue"]

            - daily["forecast_rider_cost"]

            - daily["forecast_packaging_cost"]

            - daily["forecast_fixed_cost"],

            daily["forecast_contribution"],

            atol=0.01,

            rtol=0

        )

    )

    check(

        "Daily and weekly forecast totals reconcile",

        np.isclose(

            daily["forecast_orders"].sum(),

            weekly["forecast_orders"].sum()

        )

    )

    return pd.DataFrame(checks)


# =========================================================
# MAIN EXECUTION
# =========================================================

def main():

    history = load_history()

    backtests = pd.concat(

        [

            backtest(group.sort_values("date"))

            for _, group in history.groupby("city")

        ],

        ignore_index=True

    )

    model_comparison, best_models = select_models(
        backtests
    )

    daily = generate_forecasts(
        history,
        backtests,
        best_models
    )

    weekly = create_weekly_forecast(daily)

    validation = validate(
        history,
        backtests,
        daily,
        weekly
    )

    reports = {

        "historical_daily": history,

        "backtest_predictions": backtests,

        "model_comparison": model_comparison,

        "selected_models": best_models,

        "daily_forecast": daily,

        "weekly_forecast": weekly,

        "forecast_validation": validation

    }

    for name, report in reports.items():

        report.to_csv(

            OUTPUT_DIR / f"{name}.csv",

            index=False

        )

    total_orders = daily[
        "forecast_orders"
    ].sum()

    total_contribution = daily[
        "forecast_contribution"
    ].sum()

    summary = {

        "forecast_start":
            str(daily["date"].min().date()),

        "forecast_end":
            str(daily["date"].max().date()),

        "forecast_days": FORECAST_DAYS,

        "forecast_orders": float(total_orders),

        "forecast_revenue": float(
            daily["forecast_revenue"].sum()
        ),

        "forecast_fixed_cost": float(
            daily["forecast_fixed_cost"].sum()
        ),

        "forecast_contribution": float(
            total_contribution
        ),

        "forecast_margin_per_order": (
            float(total_contribution / total_orders)
            if total_orders > 0
            else None
        ),

        "validation_checks_passed":
            int(validation["passed"].sum())

    }

    with open(

        OUTPUT_DIR / "forecast_summary.json",

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(summary, file, indent=4)

    print("\nMODEL COMPARISON")

    print(
        model_comparison.round(4).to_string(index=False)
    )

    print("\nSELECTED MODELS")

    print(
        best_models.round(4).to_string(index=False)
    )

    print("\nWEEKLY FORECAST")

    print(
        weekly.round(2).to_string(index=False)
    )

    print("\nFORECAST SUMMARY")

    print(
        json.dumps(summary, indent=4)
    )

    print("\nVALIDATION")

    print(
        validation.to_string(index=False)
    )

    print("\nForecasting completed successfully.")


if __name__ == "__main__":

    main()