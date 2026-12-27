import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from dashboard.data_loader import load_report

from dashboard.components import (
    format_currency,
    financial_metric
)

from dashboard.strategy_engine import (
    prepare_strategy_baseline,
    simulate_strategy
)


TEAL = "#0D9488"
RED = "#DC2626"
NAVY = "#0F172A"
SLATE = "#64748B"


# =========================================================
# FORECAST REPORTS
# =========================================================

def load_forecasting_reports():

    names = [
        "historical_daily",
        "model_comparison",
        "selected_models",
        "daily_forecast",
        "weekly_forecast",
        "forecast_validation",
        "backtest_predictions"
    ]

    return {
        name: load_report(
            f"forecasting/{name}.csv"
        )
        for name in names
    }


# =========================================================
# FORECAST VISUALISATION
# =========================================================

def render_forecast(reports):

    st.subheader("Four-week demand forecast")

    history = reports["historical_daily"].copy()
    future = reports["daily_forecast"].copy()

    history["date"] = pd.to_datetime(history["date"])
    future["date"] = pd.to_datetime(future["date"])

    city = st.selectbox(
        "Forecast geography",
        ["All cities"] + sorted(
            future["city"].unique().tolist()
        )
    )

    if city != "All cities":

        history = history.loc[history["city"] == city]
        future = future.loc[future["city"] == city]

    orders = future["forecast_orders"].sum()

    contribution = future[
        "forecast_contribution"
    ].sum()

    columns = st.columns(4)

    columns[0].metric(
        "Forecast orders",
        f"{orders:,.0f}"
    )

    columns[1].metric(
        "Forecast revenue",
        format_currency(
            future["forecast_revenue"].sum()
        )
    )

    with columns[2]:

        financial_metric(
            "Forecast contribution",
            contribution
        )

    with columns[3]:

        financial_metric(
            "Forecast margin / order",
            contribution / orders
            if orders > 0 else None
        )

    historical = (
        history.groupby("date", as_index=False)
        ["orders"].sum()
    )

    projected = (
        future.groupby("date", as_index=False)
        [
            [
                "forecast_orders",
                "lower_orders",
                "upper_orders"
            ]
        ].sum()
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=historical["date"],
        y=historical["orders"],
        mode="lines",
        name="Historical orders",
        line=dict(color=NAVY, width=2)
    ))

    fig.add_trace(go.Scatter(
        x=projected["date"],
        y=projected["upper_orders"],
        mode="lines",
        line=dict(width=0),
        showlegend=False
    ))

    fig.add_trace(go.Scatter(
        x=projected["date"],
        y=projected["lower_orders"],
        mode="lines",
        fill="tonexty",
        fillcolor="rgba(13,148,136,0.15)",
        line=dict(width=0),
        name="Empirical uncertainty scenario"
    ))

    fig.add_trace(go.Scatter(
        x=projected["date"],
        y=projected["forecast_orders"],
        mode="lines",
        name="Forecast",
        line=dict(
            color=TEAL,
            width=3,
            dash="dash"
        )
    ))

    fig.update_layout(
        template="plotly_white",
        height=460,
        xaxis_title="Date",
        yaxis_title="Night orders",
        legend=dict(orientation="h", y=1.12)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Forecast horizon: 28 days after the historical "
        "observation period. Shaded bounds are empirical "
        "error-based scenarios, not calibrated prediction "
        "intervals."
    )

    weekly = (
        future.groupby("forecast_week", as_index=False)
        .agg(
            orders=("forecast_orders", "sum"),
            revenue=("forecast_revenue", "sum"),
            fixed_cost=("forecast_fixed_cost", "sum"),
            contribution=("forecast_contribution", "sum")
        )
    )

    weekly["status"] = np.where(
        weekly["contribution"] >= 0,
        "Positive",
        "Negative"
    )

    fig = px.bar(
        weekly,
        x="forecast_week",
        y="contribution",
        color="status",
        color_discrete_map={
            "Positive": TEAL,
            "Negative": RED
        },
        text_auto=".3s"
    )

    fig.update_layout(
        template="plotly_white",
        height=350,
        xaxis_title="Forecast week",
        yaxis_title="Contribution (₹)",
        showlegend=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        weekly.round(2),
        hide_index=True,
        use_container_width=True
    )


# =========================================================
# MODEL PERFORMANCE
# =========================================================

def render_model_evaluation(reports):

    st.subheader("How reliable are the forecasts?")

    comparison = reports["model_comparison"]

    fig = px.bar(
        comparison,
        x="city",
        y="wape",
        color="model",
        barmode="group",
        text_auto=".2f"
    )

    fig.update_layout(
        template="plotly_white",
        height=400,
        yaxis_title="Validation WAPE (%)",
        xaxis_title=None
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.markdown("#### Selected forecasting models")

    st.dataframe(
        reports["selected_models"].round(4),
        hide_index=True,
        use_container_width=True
    )

    with st.expander("Complete model comparison"):

        st.dataframe(
            comparison.round(4),
            hide_index=True,
            use_container_width=True
        )

    with st.expander("Backtesting predictions"):

        st.dataframe(
            reports["backtest_predictions"].round(4),
            hide_index=True,
            use_container_width=True
        )

    validation = reports["forecast_validation"]

    with st.expander("Forecast validation checks"):

        st.dataframe(
            validation,
            hide_index=True,
            use_container_width=True
        )

    st.info(
        "Models were evaluated using chronological "
        "seven-day validation windows. Model selection "
        "does not use future observations."
    )

    st.caption(
        "Seven-day backtest accuracy does not directly "
        "establish 28-day forecast accuracy. The short "
        "historical period limits long-term reliability."
    )


# =========================================================
# STRATEGY SIMULATION
# =========================================================

def render_strategy_simulator(data, reports):

    st.subheader("Operational strategy simulator")

    profile, stores = prepare_strategy_baseline(
        reports["daily_forecast"],
        data["orders"],
        data["store_nights"]
    )

    baseline = simulate_strategy(
        profile,
        stores
    )

    # Confirm that scenario baseline matches forecast.
    expected = reports["daily_forecast"][
        "forecast_contribution"
    ].sum()

    if not np.isclose(
        baseline["contribution"],
        expected,
        atol=0.10,
        rtol=0
    ):

        st.error(
            "Strategy baseline does not reconcile "
            "with the financial forecast."
        )

        return

    st.caption(
        "All scenarios cover the same four-week forecast "
        "period. Assumptions are independent of the "
        "forecast visualisation's city selector."
    )

    left, right = st.columns(2)

    with left:

        hours = st.select_slider(
            "Night operating window",
            options=[2, 3, 4],
            value=4,
            format_func=lambda x: f"12 AM – {x} AM"
        )

        suspended = st.multiselect(
            "Stores to suspend",
            stores["store_id"].tolist()
        )

        closure_savings = st.slider(
            "Avoidable costs at suspended stores (%)",
            0, 100, 75, 5
        )

    with right:

        hours_savings = st.slider(
            "Shorter-hours fixed cost savings (%)",
            0, 75, 0, 5,
            disabled=(hours == 4)
        )

        growth = st.slider(
            "Demand change at retained operations (%)",
            -30, 100, 0, 5
        )

        extra = st.slider(
            "Additional contribution per order (₹)",
            0, 40, 0, 1
        )

    scenario = simulate_strategy(
        profile,
        stores,
        name="Custom strategy",
        operating_hours=hours,
        suspended_stores=suspended,
        closure_savings_pct=closure_savings,
        shorter_hours_savings_pct=hours_savings,
        demand_growth_pct=growth,
        extra_contribution=extra
    )

    columns = st.columns(3)

    columns[0].metric(
        "Projected orders",
        f"{scenario['projected_orders']:,.0f}"
    )

    columns[1].metric(
        "Demand relative to baseline",
        f"{scenario['demand_retained_pct']:.1f}%"
    )

    columns[2].metric(
        "Active stores",
        scenario["active_stores"]
    )

    columns = st.columns(3)

    with columns[0]:

        financial_metric(
            "Projected contribution",
            scenario["contribution"]
        )

    with columns[1]:

        financial_metric(
            "Improvement over baseline",
            scenario["improvement"]
        )

    with columns[2]:

        financial_metric(
            "Fixed cost savings",
            scenario["fixed_cost_savings"]
        )

    if scenario["contribution"] >= 0:

        st.success(
            "This scenario achieves positive "
            "contribution under the selected assumptions."
        )

    elif scenario["improvement"] > 0:

        st.warning(
            "This scenario reduces losses but "
            "does not reach profitability."
        )

    else:

        st.error(
            "This scenario does not improve "
            "baseline contribution."
        )

    render_strategy_comparison(
        profile,
        stores,
        baseline,
        scenario
    )


# =========================================================
# STRATEGY COMPARISON
# =========================================================

def render_strategy_comparison(
    profile, stores, baseline, custom
):

    st.subheader("Compare management strategies")

    weakest = (
        stores.sort_values("historical_margin")
        .head(4)["store_id"].tolist()
    )

    scenarios = [

        baseline,

        simulate_strategy(
            profile,
            stores,
            name="Reduced hours",
            operating_hours=2,
            shorter_hours_savings_pct=30
        ),

        simulate_strategy(
            profile,
            stores,
            name="Suspend four weakest stores",
            suspended_stores=weakest,
            closure_savings_pct=75
        ),

        simulate_strategy(
            profile,
            stores,
            name="Improved unit economics",
            extra_contribution=10,
            demand_growth_pct=-5
        ),

        simulate_strategy(
            profile,
            stores,
            name="Demand optimisation",
            demand_growth_pct=20
        ),

        simulate_strategy(
            profile,
            stores,
            name="Combined intervention",
            operating_hours=3,
            suspended_stores=weakest,
            closure_savings_pct=75,
            shorter_hours_savings_pct=15,
            extra_contribution=10,
            demand_growth_pct=10
        ),

        custom

    ]

    comparison = pd.DataFrame(scenarios)

    comparison["status"] = np.where(
        comparison["contribution"] >= 0,
        "Positive",
        "Negative"
    )

    comparison = comparison.sort_values(
        "contribution",
        ascending=False
    )

    fig = px.bar(
        comparison,
        x="contribution",
        y="strategy",
        orientation="h",
        color="status",
        color_discrete_map={
            "Positive": TEAL,
            "Negative": RED
        },
        text_auto=".3s"
    )

    fig.update_layout(
        template="plotly_white",
        height=440,
        xaxis_title="Projected contribution (₹)",
        yaxis_title=None,
        showlegend=False,
        yaxis=dict(autorange="reversed")
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        comparison.drop(columns="status").round(2),
        hide_index=True,
        use_container_width=True
    )

    st.markdown("#### Assumptions behind preset strategies")

    st.markdown("""
- Reduced hours: 12–2 AM with 30% fixed cost savings.
- Store suspension: four lowest historical contribution
  stores with 75% avoidable fixed costs.
- Improved unit economics: ₹10 extra contribution per
  order with a 5% demand reduction.
- Demand optimisation: 20% additional order volume.
- Combined intervention: shorter hours, store suspension,
  improved contribution and 10% additional retained demand.
""")

    minimum_demand = st.slider(
        "Minimum acceptable demand retention (%)",
        0, 100, 70, 5
    )

    eligible = comparison.loc[
        comparison["demand_retained_pct"]
        >= minimum_demand
    ]

    if not eligible.empty:

        best = eligible.iloc[0]

        st.info(
            f"Highest projected contribution among "
            f"eligible scenarios: {best['strategy']}. "
            f"Projected contribution: "
            f"{format_currency(best['contribution'])}."
        )

    st.download_button(
        "Download strategy comparison",
        comparison.to_csv(index=False),
        file_name="zippto_strategy_comparison.csv",
        mime="text/csv"
    )

    st.caption(
        "Preset assumptions are illustrative management "
        "inputs, not validated operational savings or "
        "causal demand estimates. Store suspension assumes "
        "no automatic transfer of lost orders to other stores."
    )


# =========================================================
# MAIN PAGE
# =========================================================

def render(data):

    st.title("Strategy & Forecasting Lab")

    st.caption(
        "Predict future demand and evaluate alternative "
        "operational strategies."
    )

    reports = load_forecasting_reports()

    render_forecast(reports)

    st.divider()

    render_model_evaluation(reports)

    st.divider()

    render_strategy_simulator(data, reports)

    st.divider()

    st.button(
        "Continue to Final Verdict →",
        type="primary",
        on_click=lambda: st.session_state.update(
            navigation="Final Verdict"
        )
    )