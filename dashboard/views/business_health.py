import streamlit as st

from dashboard.filters import render_filters

from dashboard.kpi_engine import (
    calculate_kpis,
    filter_orders,
    aggregate_metrics
)
from dashboard.components import (
    format_currency,
    format_percentage,
    financial_metric
)
import plotly.express as px


def format_currency(value):

    if value is None:
        return "N/A"

    if abs(value) >= 1e7:
        return f"₹{value / 1e7:,.2f} Cr"

    if abs(value) >= 1e5:
        return f"₹{value / 1e5:,.2f} L"

    return f"₹{value:,.2f}"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def render(data):

    st.title("Business Health")

    st.caption(
        "Evaluating the performance and financial "
        "sustainability of Zippto's delivery operations."
    )

    filters = render_filters(data["stores"])

    kpis = calculate_kpis(
        data["orders"],
        data["repeat"],
        filters
    )

    st.divider()

    first = st.columns(3)
    second = st.columns(3)

    first[0].metric(
        "Delivered orders",
        f"{kpis['orders']:,}"
    )

    first[1].metric(
        "Gross GMV",
        format_currency(kpis["gross_gmv"]),
        help="Gross transaction value before refunds."
    )

    first[2].metric(
        "Average order value",
        format_currency(kpis["aov"]),
        help="Gross GMV divided by delivered orders."
    )

    second[0].metric(
        "Contribution margin / order",
        format_currency(kpis["margin_per_order"]),
        help=(
            "Contribution after variable expenses "
            "and allocated night store expenses."
        )
    )

    second[1].metric(
        "Repeat rate",
        format_percentage(kpis["repeat_rate"]),
        help=(
            "Percentage of active customers with "
            "at least two orders within the selected scope."
        )
    )

    second[2].metric(
        "On-time delivery",
        format_percentage(kpis["on_time_pct"]),
        help=(
            "Percentage delivered within the "
            "promised delivery duration."
        )
    )

    st.write("")

    if kpis["orders"] == 0:

        st.warning(
            "No delivered orders match the selected filters."
        )

        return

    extra = st.columns(3)

    extra[0].metric(
        "Net GMV",
        format_currency(kpis["net_gmv"])
    )

    extra[1].metric(
        "Total contribution",
        format_currency(kpis["total_margin"])
    )

    extra[2].metric(
        "Refunded GMV",
        format_percentage(kpis["refund_rate"])
    )

    st.divider()

    df = filter_orders(
        data["orders"],
        filters
    )

    daily = aggregate_metrics(
        df,
        "order_date"
    ).sort_values("order_date")

    left, right = st.columns(2)

    with left:

        fig = px.line(
            daily,
            x="order_date",
            y="orders",
            title="Daily order demand",
            markers=True,
            color_discrete_sequence=["#0D9488"]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Delivered orders",
            template="plotly_white"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        fig = px.line(
            daily,
            x="order_date",
            y="total_margin",
            title="Daily contribution margin",
            markers=True,
            color_discrete_sequence=["#0D9488"]
        )

        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="#DC2626"
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Contribution (₹)",
            template="plotly_white"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Performance drill-down")

    drill = st.radio(
        "Break down performance by",
        ["City", "Store", "Week", "Hour"],
        horizontal=True
    )

    group_column = {

        "City": "city",
        "Store": "store_id",
        "Week": "week_number",
        "Hour": "order_hour"

    }[drill]

    breakdown = aggregate_metrics(
        df,
        group_column
    )

    breakdown = breakdown.sort_values(
        "total_margin"
    )

    breakdown["financial_status"] = (
        breakdown["total_margin"]
        .apply(
            lambda x: (
                "Profitable"
                if x >= 0
                else "Loss-making"
            )
        )
    )

    fig = px.bar(
        breakdown,
        x=group_column,
        y="total_margin",
        color="financial_status",
        color_discrete_map={
            "Profitable": "#0D9488",
            "Loss-making": "#DC2626"
        },
        title=f"Contribution margin by {drill.lower()}"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title=drill,
        yaxis_title="Contribution (₹)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        breakdown.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Business interpretation")

    if kpis["total_margin"] < 0:

        st.error(
            f"The selected operations generated a "
            f"contribution loss of "
            f"{format_currency(abs(kpis['total_margin']))}. "
            f"Further financial and operational "
            f"investigation is required."
        )

    else:

        st.success(
            f"The selected operations generated "
            f"positive contribution of "
            f"{format_currency(kpis['total_margin'])}."
        )

    st.caption(
        "Filtered contribution includes allocated "
        "shared store costs. Positive contribution "
        "does not necessarily imply overall company profitability."
    )