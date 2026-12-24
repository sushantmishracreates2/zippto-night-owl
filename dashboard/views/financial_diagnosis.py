import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from dashboard.components import (
    format_currency,
    financial_metric
)

from dashboard.filters import render_filters

from dashboard.kpi_engine import (
    filter_orders,
    calculate_kpis
)

from dashboard.data_loader import load_report


TEAL = "#0D9488"
RED = "#DC2626"
NAVY = "#0F172A"
SLATE = "#64748B"
AMBER = "#D97706"


# =========================================================
# FINANCIAL COLUMN RESOLUTION
# =========================================================

def resolve_column(df, *candidates):

    for column in candidates:

        if column in df.columns:
            return column

    raise KeyError(
        f"Expected one of {candidates}. "
        f"Available columns: {list(df.columns)}"
    )


def prepare_financial_data(df):

    df = df.copy()

    aliases = {

        "finance_orders": (
            "orders",
            "order_count",
            "delivered_orders"
        ),

        "finance_gmv": (
            "gross_gmv",
            "gmv",
            "total_gmv"
        ),

        "finance_refunds": (
            "refund_amount",
            "refunds",
            "total_refunds"
        ),

        "finance_revenue": (
            "net_revenue",
            "revenue",
            "total_revenue"
        ),

        "finance_rider": (
            "rider_cost",
            "total_rider_cost"
        ),

        "finance_packaging": (
            "packaging_cost",
            "total_packaging_cost"
        ),

        "finance_store": (
            "allocated_store_cost",
            "store_cost",
            "fixed_store_cost"
        ),

        "finance_margin": (
            "contribution_margin",
            "total_margin",
            "total_contribution_margin",
            "allocated_contribution_margin"
        )

    }

    for target, candidates in aliases.items():

        source = resolve_column(
            df,
            *candidates
        )

        df[target] = pd.to_numeric(
            df[source],
            errors="raise"
        )

    df["finance_variable_margin"] = (

        df["finance_revenue"]

        - df["finance_rider"]

        - df["finance_packaging"]

    )

    df["finance_total_cost"] = (

        df["finance_rider"]

        + df["finance_packaging"]

        + df["finance_store"]

    )

    return df


# =========================================================
# FINANCIAL AGGREGATION
# =========================================================

def financial_summary(df, group_by=None):

    columns = [

        "finance_orders",
        "finance_gmv",
        "finance_refunds",
        "finance_revenue",
        "finance_rider",
        "finance_packaging",
        "finance_store",
        "finance_variable_margin",
        "finance_total_cost",
        "finance_margin"

    ]

    if group_by is None:

        result = df[columns].sum().to_dict()

        return result

    result = (

        df.groupby(
            group_by,
            as_index=False
        )[columns]

        .sum()

    )

    denominator = result[
        "finance_orders"
    ].replace(0, np.nan)

    result["margin_per_order"] = (

        result["finance_margin"]
        / denominator

    )

    result["revenue_per_order"] = (

        result["finance_revenue"]
        / denominator

    )

    result["cost_per_order"] = (

        result["finance_total_cost"]
        / denominator

    )

    result["variable_margin_per_order"] = (

        result["finance_variable_margin"]
        / denominator

    )

    return result


# =========================================================
# PRIMARY KPI CARDS
# =========================================================

def render_kpis(kpis, summary):

    first = st.columns(3)

    first[0].metric(

        "Delivered orders",

        f"{kpis['orders']:,}"

    )

    first[1].metric(

        "Gross GMV",

        format_currency(
            kpis["gross_gmv"]
        )

    )

    first[2].metric(

        "Average order value",

        format_currency(
            kpis["aov"]
        )

    )

    second = st.columns(3)

    with second[0]:

        financial_metric(

            "Contribution margin / order",

            kpis["margin_per_order"]

        )

    second[1].metric(

        "Repeat rate",

        "N/A"

        if kpis["repeat_rate"] is None

        else f"{kpis['repeat_rate']:.2f}%"

    )

    second[2].metric(

        "On-time delivery",

        "N/A"

        if kpis["on_time_pct"] is None

        else f"{kpis['on_time_pct']:.2f}%"

    )

    st.write("")

    third = st.columns(3)

    third[0].metric(

        "Net revenue",

        format_currency(
            summary["finance_revenue"]
        )

    )

    third[1].metric(

        "Total operating costs",

        format_currency(
            summary["finance_total_cost"]
        )

    )

    with third[2]:

        financial_metric(

            "Total contribution",

            summary["finance_margin"]

        )


# =========================================================
# CONTRIBUTION WATERFALL
# =========================================================

def render_waterfall(summary):

    st.subheader(
        "Where does the money go?"
    )

    mode = st.radio(

        "Financial presentation",

        ["Per order", "Total amount"],

        horizontal=True,

        key="finance_waterfall_mode"

    )

    divisor = (

        summary["finance_orders"]

        if mode == "Per order"

        else 1

    )

    if divisor == 0:
        return

    revenue = (
        summary["finance_revenue"] / divisor
    )

    rider = (
        summary["finance_rider"] / divisor
    )

    packaging = (
        summary["finance_packaging"] / divisor
    )

    store = (
        summary["finance_store"] / divisor
    )

    variable_margin = (
        summary["finance_variable_margin"] / divisor
    )

    final_margin = (
        summary["finance_margin"] / divisor
    )

    fig = go.Figure(go.Waterfall(

        orientation="v",

        measure=[

            "absolute",
            "relative",
            "relative",
            "total",
            "relative",
            "total"

        ],

        x=[

            "Net revenue",
            "Rider costs",
            "Packaging",
            "Variable contribution",
            "Store operating costs",
            "Final contribution"

        ],

        y=[

            revenue,
            -rider,
            -packaging,
            0,
            -store,
            0

        ],

        text=[

            format_currency(revenue),
            format_currency(-rider),
            format_currency(-packaging),
            format_currency(variable_margin),
            format_currency(-store),
            format_currency(final_margin)

        ],

        textposition="outside",

        increasing={
            "marker": {"color": TEAL}
        },

        decreasing={
            "marker": {"color": RED}
        },

        totals={
            "marker": {"color": NAVY}
        },

        connector={
            "line": {"color": SLATE}
        }

    ))

    fig.add_hline(

        y=0,

        line_color=SLATE,

        line_dash="dash"

    )

    fig.update_layout(

        template="plotly_white",

        height=470,

        showlegend=False,

        yaxis_title=(

            "INR per order"

            if mode == "Per order"

            else "INR"

        ),

        margin=dict(
            t=50, b=30
        )

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    if variable_margin > 0 and final_margin < 0:

        st.warning(

            "Orders generate positive contribution "
            "before store operating costs, but the "
            "current contribution is insufficient "
            "to recover those costs."

        )

    elif final_margin >= 0:

        st.success(

            "The selected operations recover "
            "their allocated operating costs."

        )

    else:

        st.error(

            "The selected operations fail to "
            "generate positive contribution even "
            "before fixed store costs."

        )


# =========================================================
# COST STRUCTURE
# =========================================================

def render_cost_structure(summary):

    st.subheader(
        "Operating cost structure"
    )

    costs = pd.DataFrame({

        "Cost component": [

            "Rider costs",
            "Packaging",
            "Store operating costs"

        ],

        "Amount": [

            summary["finance_rider"],
            summary["finance_packaging"],
            summary["finance_store"]

        ]

    })

    left, right = st.columns([1, 1])

    with left:

        fig = px.pie(

            costs,

            names="Cost component",

            values="Amount",

            hole=0.62,

            color="Cost component",

            color_discrete_map={

                "Rider costs": "#2563EB",

                "Packaging": AMBER,

                "Store operating costs": RED

            }

        )

        fig.update_traces(

            textposition="inside",

            textinfo="percent"

        )

        fig.update_layout(

            template="plotly_white",

            height=360,

            legend=dict(
                orientation="h",
                y=-0.1
            ),

            annotations=[{

                "text": format_currency(
                    summary["finance_total_cost"]
                ),

                "x": 0.5,

                "y": 0.5,

                "font_size": 20,

                "showarrow": False

            }]

        )

        st.plotly_chart(

            fig,

            use_container_width=True

        )

    with right:

        total_cost = summary[
            "finance_total_cost"
        ]

        revenue = summary[
            "finance_revenue"
        ]

        costs["Cost share (%)"] = (

            100 * costs["Amount"] / total_cost

            if total_cost > 0

            else 0

        )

        costs["Cost / order"] = (

            costs["Amount"]

            / summary["finance_orders"]

        )

        st.dataframe(

            costs.round(2),

            hide_index=True,

            use_container_width=True

        )

        if revenue > 0:

            recovery = (

                100 * total_cost / revenue

            )

            st.metric(

                "Operating cost / net revenue",

                f"{recovery:.2f}%"

            )

            st.caption(

                "Values above 100% indicate "
                "negative contribution."

            )


# =========================================================
# DAY VS NIGHT COMPARISON
# =========================================================

def render_day_night_comparison():

    st.subheader(
        "Why are night orders less profitable?"
    )

    st.caption(

        "Full post-launch benchmark across all "
        "cities and experiment groups. This "
        "reference comparison is not filtered."

    )

    overall = load_report(

        "unit_economics/overall_economics.csv"

    )

    components = {

        "net_revenue": "Net revenue",

        "rider_cost": "Rider costs",

        "packaging_cost": "Packaging",

        "store_cost": "Store costs",

        "total_margin": "Contribution"

    }

    records = []

    for _, row in overall.iterrows():

        for column, label in components.items():

            records.append({

                "Hour band": row["hour_band"],

                "Component": label,

                "Amount per order": (

                    row[column] / row["orders"]

                )

            })

    comparison = pd.DataFrame(records)

    fig = px.bar(

        comparison,

        x="Component",

        y="Amount per order",

        color="Hour band",

        barmode="group",

        color_discrete_map={

            "Day": TEAL,

            "Night": NAVY

        },

        text_auto=".2f"

    )

    fig.add_hline(

        y=0,

        line_dash="dash",

        line_color=SLATE

    )

    fig.update_layout(

        template="plotly_white",

        height=440,

        xaxis_title=None,

        yaxis_title="INR per order",

        legend_title_text=None

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.dataframe(

        overall.round(2),

        hide_index=True,

        use_container_width=True

    )


# =========================================================
# HOURLY FINANCIAL PERFORMANCE
# =========================================================

def render_hourly_performance(df):

    st.subheader(
        "When are financial losses concentrated?"
    )

    hourly = financial_summary(

        df,

        "order_hour"

    ).sort_values("order_hour")

    hourly["Hour"] = hourly[
        "order_hour"
    ].map(

        lambda hour: f"{int(hour):02d}:00"

    )

    hourly["Status"] = np.where(

        hourly["finance_margin"] >= 0,

        "Positive",

        "Negative"

    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(

            hourly,

            x="Hour",

            y="finance_margin",

            color="Status",

            color_discrete_map={

                "Positive": TEAL,

                "Negative": RED

            },

            hover_data=[

                "finance_orders",

                "margin_per_order",

                "finance_revenue"

            ]

        )

        fig.update_layout(

            template="plotly_white",

            height=360,

            showlegend=False,

            yaxis_title="Total contribution (₹)",

            xaxis_title="Order hour (IST)"

        )

        st.plotly_chart(

            fig,

            use_container_width=True

        )

    with right:

        fig = go.Figure()

        fig.add_trace(go.Scatter(

            x=hourly["Hour"],

            y=hourly["margin_per_order"],

            mode="lines+markers",

            line=dict(

                color=TEAL,

                width=3

            ),

            name="Margin per order"

        ))

        fig.add_hline(

            y=0,

            line_color=SLATE,

            line_dash="dash"

        )

        fig.update_layout(

            template="plotly_white",

            height=360,

            yaxis_title="Contribution per order (₹)",

            xaxis_title="Order hour (IST)"

        )

        st.plotly_chart(

            fig,

            use_container_width=True

        )

    st.caption(

        "Hourly contribution includes allocated "
        "store costs. Removing an operating hour "
        "does not automatically eliminate its "
        "allocated share of fixed costs."

    )


# =========================================================
# REGIONAL COST BREAKDOWN
# =========================================================

def render_regional_costs(df):

    st.subheader(
        "Regional cost drivers"
    )

    cities = financial_summary(

        df,

        "city"

    )

    for component in [

        "finance_rider",

        "finance_packaging",

        "finance_store"

    ]:

        cities[component + "_per_order"] = (

            cities[component]

            / cities["finance_orders"]

        )

    fig = go.Figure()

    for column, label, colour in [

        (
            "finance_rider_per_order",
            "Rider costs",
            "#2563EB"
        ),

        (
            "finance_packaging_per_order",
            "Packaging",
            AMBER
        ),

        (
            "finance_store_per_order",
            "Store costs",
            RED
        )

    ]:

        fig.add_trace(go.Bar(

            x=cities["city"],

            y=cities[column],

            name=label,

            marker_color=colour

        ))

    fig.add_trace(go.Scatter(

        x=cities["city"],

        y=cities["revenue_per_order"],

        name="Revenue per order",

        mode="lines+markers",

        line=dict(

            color=TEAL,

            width=3

        )

    ))

    fig.update_layout(

        barmode="stack",

        template="plotly_white",

        height=430,

        yaxis_title="INR per order",

        xaxis_title=None,

        legend=dict(

            orientation="h",

            y=1.15

        )

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.caption(

        "The revenue line must exceed the stacked "
        "operating costs for a city to generate "
        "positive contribution."

    )

    st.dataframe(

        cities.round(2),

        hide_index=True,

        use_container_width=True

    )

    st.download_button(

        "Download regional cost breakdown",

        cities.to_csv(index=False),

        file_name="zippto_regional_costs.csv",

        mime="text/csv"

    )


# =========================================================
# REFUND SENSITIVITY
# =========================================================

def render_refund_sensitivity(summary):

    st.subheader(
        "Could the financial losses be understated?"
    )

    st.write(

        "The supplied financial model calculates "
        "merchandise contribution from GMV less "
        "discounts. We additionally test the "
        "impact of reversing merchandise margin "
        "on refunded GMV."

    )

    reversal = st.slider(

        "Merchandise margin reversed on refunds (%)",

        min_value=0,

        max_value=22,

        value=22,

        step=1,

        key="refund_sensitivity"

    )

    adjustment = (

        summary["finance_refunds"]

        * reversal / 100

    )

    adjusted_margin = (

        summary["finance_margin"]

        - adjustment

    )

    columns = st.columns(3)

    with columns[0]:

        financial_metric(

            "Official contribution",

            summary["finance_margin"]

        )

    with columns[1]:

        financial_metric(

            "Refund adjustment",

            -adjustment

        )

    with columns[2]:

        financial_metric(

            "Adjusted contribution",

            adjusted_margin

        )

    fig = go.Figure(go.Bar(

        x=[

            "Official cost model",

            "Refund-adjusted model"

        ],

        y=[

            summary["finance_margin"],

            adjusted_margin

        ],

        marker_color=[

            NAVY,

            RED if adjusted_margin < 0 else TEAL

        ],

        text=[

            format_currency(
                summary["finance_margin"]
            ),

            format_currency(
                adjusted_margin
            )

        ],

        textposition="outside"

    ))

    fig.update_layout(

        template="plotly_white",

        height=330,

        yaxis_title="Contribution (₹)"

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.caption(

        "This is a sensitivity analysis, not a "
        "replacement for the official cost model. "
        "Actual refund economics depend on inventory "
        "recovery and refund-related costs."

    )


# =========================================================
# BREAK-EVEN SIMULATOR
# =========================================================

def render_break_even(data):

    st.subheader(
        "Path to profitability"
    )

    st.caption(

        "Scenario analysis for full night operations. "
        "Select a city independently of the page "
        "filters. All post-launch weeks are included."

    )

    ledger = data["store_nights"].copy()

    city = st.selectbox(

        "Scenario geography",

        ["All cities"] +

        sorted(
            ledger["city"].unique().tolist()
        ),

        key="finance_scenario_city"

    )

    if city != "All cities":

        ledger = ledger.loc[

            ledger["city"] == city

        ]

    base_orders = ledger[
        "night_orders"
    ].sum()

    base_variable = ledger[
        "variable_margin"
    ].sum()

    base_fixed = ledger[
        "fixed_store_cost"
    ].sum()

    base_margin = ledger[
        "contribution_margin"
    ].sum()

    if base_orders <= 0:

        st.warning(
            "No baseline orders are available."
        )

        return

    base_unit = (
        base_variable / base_orders
    )

    st.markdown(
        "#### Adjust operational assumptions"
    )

    left, middle, right = st.columns(3)

    with left:

        growth = st.slider(

            "Order growth (%)",

            0, 150, 0, 5,

            key="finance_growth"

        )

    with middle:

        reduction = st.slider(

            "Fixed cost reduction (%)",

            0, 75, 0, 5,

            key="finance_cost_reduction"

        )

    with right:

        extra = st.slider(

            "Extra contribution / order (₹)",

            0, 40, 0, 1,

            key="finance_extra_contribution"

        )

    projected_orders = round(

        base_orders * (1 + growth / 100)

    )

    projected_fixed = (

        base_fixed * (1 - reduction / 100)

    )

    projected_unit = (

        base_unit + extra

    )

    projected_variable = (

        projected_orders * projected_unit

    )

    projected_margin = (

        projected_variable - projected_fixed

    )

    improvement = (

        projected_margin - base_margin

    )

    break_even_orders = (

        int(np.ceil(
            projected_fixed / projected_unit
        ))

        if projected_unit > 0

        else None

    )

    recovery = (

        100 * projected_variable
        / projected_fixed

        if projected_fixed > 0

        else None

    )

    first = st.columns(3)

    first[0].metric(

        "Projected orders",

        f"{projected_orders:,}"

    )

    first[1].metric(

        "Break-even orders",

        f"{break_even_orders:,}"

        if break_even_orders is not None

        else "Not attainable"

    )

    first[2].metric(

        "Projected fixed costs",

        format_currency(projected_fixed)

    )

    second = st.columns(3)

    with second[0]:

        financial_metric(

            "Projected contribution",

            projected_margin

        )

    with second[1]:

        financial_metric(

            "Projected margin / order",

            projected_margin / projected_orders

        )

    with second[2]:

        financial_metric(

            "Improvement over baseline",

            improvement

        )

    if recovery is not None:

        st.write(

            f"**Fixed cost recovery: "
            f"{recovery:.1f}%**"

        )

        st.progress(

            float(
                np.clip(recovery / 100, 0, 1)
            )

        )

    if projected_margin >= 0:

        st.success(

            "The selected scenario achieves "
            "break-even under the stated assumptions."

        )

    else:

        st.warning(

            f"An additional "
            f"{format_currency(-projected_margin)} "
            "in contribution is required."

        )

    scenario = pd.DataFrame({

        "Metric": [

            "Orders",

            "Variable contribution",

            "Fixed store costs",

            "Final contribution"

        ],

        "Baseline": [

            base_orders,

            base_variable,

            base_fixed,

            base_margin

        ],

        "Scenario": [

            projected_orders,

            projected_variable,

            projected_fixed,

            projected_margin

        ]

    })

    st.dataframe(

        scenario.round(2),

        hide_index=True,

        use_container_width=True

    )

    fig = go.Figure()

    maximum_orders = max(

        base_orders * 2.5,

        projected_orders * 1.25,

        (break_even_orders or 0) * 1.2

    )

    volume = np.linspace(

        0,

        maximum_orders,

        100

    )

    fig.add_trace(go.Scatter(

        x=volume,

        y=volume * projected_unit - projected_fixed,

        mode="lines",

        name="Scenario contribution",

        line=dict(

            color=TEAL,

            width=3

        )

    ))

    fig.add_trace(go.Scatter(

        x=[base_orders],

        y=[base_margin],

        mode="markers",

        name="Actual baseline",

        marker=dict(

            color=RED,

            size=12

        )

    ))

    fig.add_trace(go.Scatter(

        x=[projected_orders],

        y=[projected_margin],

        mode="markers",

        name="Selected scenario",

        marker=dict(

            color=NAVY,

            size=12

        )

    ))

    fig.add_hline(

        y=0,

        line_dash="dash",

        line_color=SLATE

    )

    if break_even_orders is not None:

        fig.add_vline(

            x=break_even_orders,

            line_dash="dot",

            line_color=AMBER,

            annotation_text="Break-even"

        )

    fig.update_layout(

        template="plotly_white",

        height=420,

        xaxis_title="Delivered night orders",

        yaxis_title="Contribution (₹)",

        legend=dict(

            orientation="h",

            y=1.15

        )

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.download_button(

        "Download profitability scenario",

        scenario.to_csv(index=False),

        file_name="zippto_profitability_scenario.csv",

        mime="text/csv"

    )

    st.caption(

        "The calculator assumes unchanged baseline "
        "unit economics apart from the selected "
        "adjustments. Cost savings and demand growth "
        "are assumptions, not experimentally "
        "validated outcomes."

    )


# =========================================================
# MANAGEMENT RECOMMENDATIONS
# =========================================================

def render_recommendations(summary):

    st.subheader(
        "Financial diagnosis and management actions"
    )

    variable = summary[
        "finance_variable_margin"
    ]

    fixed = summary[
        "finance_store"
    ]

    margin = summary[
        "finance_margin"
    ]

    if margin < 0 and variable > 0:

        st.warning(

            "Diagnosis: Positive variable contribution "
            "is being overwhelmed by allocated "
            "store operating costs."

        )

        if variable > 0:

            growth_needed = (

                max(0, fixed / variable - 1)

                * 100

            )

            reduction_needed = (

                -margin / fixed * 100

                if fixed > 0

                else 0

            )

            left, right = st.columns(2)

            left.metric(

                "Volume increase to break even",

                f"{growth_needed:.1f}%"

            )

            right.metric(

                "Fixed cost reduction to break even",

                f"{reduction_needed:.1f}%"

            )

        st.markdown("""

**Recommended management actions**

- Improve order density at existing night-enabled stores.
- Prioritise restructuring stores with large break-even gaps.
- Evaluate targeted delivery incentives instead of blanket subsidies.
- Test reduced operating hours only where avoidable cost savings exceed lost variable contribution.
- Monitor refund rates and merchandise contribution alongside order growth.

""")

    elif margin < 0:

        st.error(

            "Diagnosis: The selected operations "
            "have negative variable contribution. "
            "Increasing volume alone may worsen losses."

        )

    else:

        st.success(

            "Diagnosis: The selected operations "
            "generate positive contribution."

        )

        st.write(

            "Preserve profitable unit economics "
            "while evaluating opportunities "
            "for sustainable growth."

        )

    st.caption(

        "Break-even requirements are conditional "
        "on unchanged unit economics. Under group "
        "or hour filters, fixed costs represent "
        "allocated shares rather than independently "
        "avoidable operating expenses."

    )


# =========================================================
# MAIN PAGE
# =========================================================

def render(data):

    st.title("Financial Diagnosis")

    st.caption(

        "Investigating the financial drivers of "
        "night delivery losses and identifying "
        "a potential path towards profitability."

    )

    filters = render_filters(

        data["stores"]

    )

    df = filter_orders(

        data["orders"],

        filters

    )

    if df.empty:

        st.warning(

            "No orders match the selected filters."

        )

        return

    try:

        df = prepare_financial_data(df)

    except KeyError as error:

        st.error(str(error))

        return

    summary = financial_summary(df)

    kpis = calculate_kpis(

        data["orders"],

        data["repeat"],

        filters

    )

    # Financial reconciliation

    expected_margin = (

        summary["finance_revenue"]

        - summary["finance_total_cost"]

    )

    if not np.isclose(

        expected_margin,

        summary["finance_margin"],

        atol=0.05,

        rtol=0

    ):

        st.error(

            "Financial reconciliation failed. "
            "Check the dashboard cost aggregates."

        )

        return

    st.caption(

        "Primary financial analysis follows the "
        "selected filters. Full-operation benchmarks "
        "and scenario assumptions are labelled separately."

    )

    st.divider()

    render_kpis(kpis, summary)

    st.divider()

    render_waterfall(summary)

    render_cost_structure(summary)

    st.divider()

    render_day_night_comparison()

    st.divider()

    render_hourly_performance(df)

    st.divider()

    render_regional_costs(df)

    st.divider()

    render_refund_sensitivity(summary)

    st.divider()

    render_break_even(data)

    st.divider()

    render_recommendations(summary)

    st.divider()

    st.subheader(
        "Next investigative question"
    )

    st.write(

        "The financial evidence supports the CFO's "
        "concerns. We must now investigate whether "
        "the delivery fee experiment generates "
        "sufficient sustainable customer value "
        "to justify its cost."

    )

    st.button(

        "Continue to Growth & Experiment →",

        type="primary",

        on_click=navigate_to_growth

    )


def navigate_to_growth():

    st.session_state["navigation"] = (

        "Growth & Experiment"

    )