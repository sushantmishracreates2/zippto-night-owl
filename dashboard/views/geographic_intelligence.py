import numpy as np
import pandas as pd
import streamlit as st
from dashboard.presentation import compact_dataframe
import plotly.express as px
import plotly.graph_objects as go

from dashboard.components import (
    format_currency,
    financial_metric
)

from dashboard.filters import render_filters

from dashboard.kpi_engine import (
    filter_orders,
    aggregate_metrics,
    calculate_kpis
)


CITY_COORDINATES = {

    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Hyderabad": (17.3850, 78.4867),
    "Gurugram": (28.4595, 77.0266)

}


# =========================================================
# CITY PERFORMANCE
# =========================================================

def prepare_city_metrics(df):

    cities = aggregate_metrics(
        df,
        "city"
    )

    cities["latitude"] = cities["city"].map(
        lambda city: CITY_COORDINATES[city][0]
    )

    cities["longitude"] = cities["city"].map(
        lambda city: CITY_COORDINATES[city][1]
    )

    cities["loss"] = (
        -cities["total_margin"]
    ).clip(lower=0)

    total_loss = cities["loss"].sum()

    cities["loss_share_pct"] = (

        100 * cities["loss"] / total_loss

        if total_loss > 0 else 0

    )

    cities["order_share_pct"] = (
        100 * cities["orders"]
        / cities["orders"].sum()
    )

    cities["refund_rate"] = (
        100 * cities["refund_amount"]
        / cities["gross_gmv"].replace(0, np.nan)
    )

    cities["financial_status"] = np.where(

        cities["total_margin"] >= 0,

        "Positive contribution",

        "Negative contribution"

    )

    cities["marker_size"] = (
        cities["total_margin"].abs()
    ).clip(lower=1)

    return cities


# =========================================================
# GEOGRAPHIC MAP
# =========================================================

def render_city_map(cities):

    fig = px.scatter_geo(

        cities,

        lat="latitude",

        lon="longitude",

        size="marker_size",

        color="financial_status",

        text="city",

        hover_name="city",

        hover_data={

            "orders": ":,",

            "total_margin": ":,.2f",

            "margin_per_order": ":,.2f",

            "loss_share_pct": ":.2f",

            "on_time_pct": ":.2f",

            "latitude": False,

            "longitude": False,

            "marker_size": False,

            "financial_status": False

        },

        color_discrete_map={

            "Positive contribution": "#0D9488",

            "Negative contribution": "#DC2626"

        },

        size_max=48

    )

    fig.update_traces(

        textposition="top center",

        marker=dict(

            opacity=0.8,

            line=dict(
                width=1,
                color="white"
            )

        )

    )

    fig.update_geos(

        projection_type="mercator",

        lataxis_range=[7, 34],

        lonaxis_range=[67, 91],

        showland=True,

        landcolor="#E2E8F0",

        showcountries=True,

        countrycolor="#94A3B8",

        showocean=True,

        oceancolor="#F0F9FF",

        showcoastlines=True,

        coastlinecolor="#94A3B8",

        bgcolor="#FFFFFF"

    )

    fig.update_layout(

        height=500,

        margin=dict(
            l=0, r=0, t=10, b=10
        ),

        legend_title_text=None,

        legend=dict(

            orientation="h",

            y=-0.05

        )

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.caption(
        "Marker size represents absolute contribution "
        "margin. Colour indicates positive or negative "
        "financial contribution. Locations represent "
        "city centres, not individual stores."
    )


# =========================================================
# CITY COMPARISON
# =========================================================

def render_city_comparison(cities):

    ordered = cities.sort_values(
        "margin_per_order"
    )

    fig = px.bar(

        ordered,

        x="margin_per_order",

        y="city",

        orientation="h",

        color="financial_status",

        text="margin_per_order",

        color_discrete_map={

            "Positive contribution": "#0D9488",

            "Negative contribution": "#DC2626"

        }

    )

    fig.update_traces(

        texttemplate="₹%{text:,.2f}",

        textposition="outside",

        cliponaxis=False

    )

    fig.add_vline(

        x=0,

        line_color="#64748B",

        line_dash="dash"

    )

    fig.update_layout(

        template="plotly_white",

        height=420,

        showlegend=False,

        xaxis_title="Contribution margin per order (₹)",

        yaxis_title=None,

        margin=dict(
            l=10, r=60, t=20, b=20
        )

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )


# =========================================================
# LOSS CONCENTRATION
# =========================================================

def render_loss_concentration(cities):

    comparison = cities.sort_values(

        "loss_share_pct",

        ascending=False

    )

    fig = go.Figure()

    fig.add_trace(go.Bar(

        name="Share of orders",

        x=comparison["city"],

        y=comparison["order_share_pct"],

        marker_color="#0D9488",

        text=comparison["order_share_pct"],

        texttemplate="%{text:.1f}%",

        textposition="outside"

    ))

    fig.add_trace(go.Bar(

        name="Share of losses",

        x=comparison["city"],

        y=comparison["loss_share_pct"],

        marker_color="#DC2626",

        text=comparison["loss_share_pct"],

        texttemplate="%{text:.1f}%",

        textposition="outside"

    ))

    fig.update_layout(

        barmode="group",

        template="plotly_white",

        height=400,

        yaxis_title="Percentage share",

        xaxis_title=None,

        legend=dict(

            orientation="h",

            y=1.12

        ),

        margin=dict(t=65)

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )


# =========================================================
# DEMAND VS PROFITABILITY
# =========================================================

def render_demand_profitability(cities):

    fig = px.scatter(

        cities,

        x="orders",

        y="margin_per_order",

        size="gross_gmv",

        color="financial_status",

        text="city",

        hover_name="city",

        color_discrete_map={

            "Positive contribution": "#0D9488",

            "Negative contribution": "#DC2626"

        },

        size_max=40

    )

    fig.update_traces(

        textposition="top center"

    )

    fig.add_hline(

        y=0,

        line_dash="dash",

        line_color="#64748B",

        annotation_text="Break-even"

    )

    fig.update_layout(

        template="plotly_white",

        height=400,

        xaxis_title="Delivered orders",

        yaxis_title="Contribution margin per order (₹)",

        showlegend=False

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )


# =========================================================
# STORE INTELLIGENCE
# =========================================================

def prepare_store_metrics(store_nights):

    stores = (

        store_nights.groupby(

            ["city", "store_id"],

            as_index=False

        )

        .agg(

            operating_nights=(
                "night_date", "count"
            ),

            orders=(
                "night_orders", "sum"
            ),

            variable_margin=(
                "variable_margin", "sum"
            ),

            fixed_cost=(
                "fixed_store_cost", "sum"
            ),

            total_margin=(
                "contribution_margin", "sum"
            ),

            profitable_nights=(

                "contribution_margin",

                lambda values: (values > 0).sum()

            ),

            zero_order_nights=(

                "night_orders",

                lambda values: (values == 0).sum()

            )

        )

    )

    stores["orders_per_night"] = (

        stores["orders"]

        / stores["operating_nights"]

    )

    stores["margin_per_order"] = (

        stores["total_margin"]

        / stores["orders"].replace(0, np.nan)

    )

    stores["profitable_nights_pct"] = (

        100 * stores["profitable_nights"]

        / stores["operating_nights"]

    )

    stores["variable_margin_per_order"] = (

        stores["variable_margin"]

        / stores["orders"].replace(0, np.nan)

    )

    stores["fixed_cost_per_night"] = (

        stores["fixed_cost"]

        / stores["operating_nights"]

    )

    stores["break_even_orders"] = np.where(

        stores["variable_margin_per_order"] > 0,

        stores["fixed_cost_per_night"]

        / stores["variable_margin_per_order"],

        np.nan

    )

    stores["required_growth_pct"] = (

        100 * (

            stores["break_even_orders"]

            / stores["orders_per_night"].replace(
                0, np.nan
            )

            - 1

        )

    ).clip(lower=0)

    return stores


# =========================================================
# RECOMMENDATION ENGINE
# =========================================================

def recommend_store(row, retain_limit, restructure_limit):

    if row["total_margin"] >= 0:

        return "Retain — positive contribution"

    growth = row["required_growth_pct"]

    if pd.isna(growth):

        return "Review unit economics"

    if growth <= retain_limit:

        return "Retain and optimise"

    if growth <= restructure_limit:

        return "Restructure operations"

    return "Evaluate selective suspension"


def render_store_intelligence(data, filters):

    st.subheader("Store-level intelligence")

    st.caption(

        "Full night-operation economics for each store. "
        "City, store and week filters apply. Experiment "
        "group and individual-hour filters do not apply "
        "because store operating costs are shared."

    )

    store_nights = data["store_nights"].copy()

    store_nights["night_date"] = pd.to_datetime(
        store_nights["night_date"]
    )

    if filters.city != "All":

        store_nights = store_nights.loc[

            store_nights["city"] == filters.city

        ]

    if filters.store_id != "All":

        store_nights = store_nights.loc[

            store_nights["store_id"] == filters.store_id

        ]

    if filters.week != "All":

        start = pd.Timestamp("2026-08-03")

        week_number = (

            (store_nights["night_date"] - start)

            .dt.days // 7 + 1

        )

        store_nights = store_nights.loc[

            week_number == int(filters.week)

        ]

    if store_nights.empty:

        st.info(
            "No night-enabled stores match "
            "the selected scope."
        )

        return

    stores = prepare_store_metrics(
        store_nights
    )

    profitable = int(
        (stores["total_margin"] > 0).sum()
    )

    loss_making = int(
        (stores["total_margin"] < 0).sum()
    )

    columns = st.columns(4)

    columns[0].metric(

        "Night-enabled stores",

        len(stores)

    )

    columns[1].metric(

        "Profitable stores",

        profitable

    )

    columns[2].metric(

        "Loss-making stores",

        loss_making

    )

    columns[3].metric(

        "Profitable store-nights",

        f"{stores['profitable_nights'].sum():,}"

    )

    st.write("")

    fig = px.bar(

        stores.sort_values("total_margin"),

        x="store_id",

        y="total_margin",

        color="city",

        hover_data=[

            "orders",

            "orders_per_night",

            "margin_per_order",

            "profitable_nights_pct"

        ],

        color_discrete_sequence=[

            "#0D9488",

            "#2563EB",

            "#D97706",

            "#7C3AED"

        ]

    )

    fig.add_hline(

        y=0,

        line_dash="dash",

        line_color="#64748B"

    )

    fig.update_layout(

        template="plotly_white",

        height=430,

        xaxis_title="Store",

        yaxis_title="Total contribution (₹)"

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    # -----------------------------------------------------
    # MANAGEMENT DECISION RULES
    # -----------------------------------------------------

    st.subheader("Store strategy recommendations")

    st.write(

        "Classify stores according to how much additional "
        "order demand would be required to reach break-even, "
        "assuming unchanged costs and contribution per order."

    )

    left, right = st.columns(2)

    with left:

        retain_limit = st.slider(

            "Optimisation threshold (%)",

            min_value=0,

            max_value=50,

            value=20,

            step=5

        )

    with right:

        restructure_limit = st.slider(

            "Restructuring threshold (%)",

            min_value=retain_limit,

            max_value=200,

            value=max(75, retain_limit),

            step=5

        )

    stores["recommendation"] = stores.apply(

        recommend_store,

        axis=1,

        args=(

            retain_limit,

            restructure_limit

        )

    )

    display_columns = [

        "city",

        "store_id",

        "orders_per_night",

        "break_even_orders",

        "required_growth_pct",

        "margin_per_order",

        "total_margin",

        "profitable_nights_pct",

        "recommendation"

    ]

    counts = stores["recommendation"].value_counts()
    for action, count in counts.items():
        st.markdown(f"**{count}** · {action}")
    with st.expander("Full store recommendations and break-even evidence"):
        compact_dataframe(

            stores[display_columns]

            .sort_values("total_margin")

            .round(2),

            hide_index=True,

            use_container_width=True,

            column_config={

                "city": "City",

                "store_id": "Store",

                "orders_per_night": "Orders/night",

                "break_even_orders": "Break-even orders/night",

                "required_growth_pct": "Required growth (%)",

                "margin_per_order": "Margin/order (₹)",

                "total_margin": "Total contribution (₹)",

                "profitable_nights_pct": "Profitable nights (%)",

                "recommendation": "Suggested action"

            }

        )

        st.download_button(

            "Download store strategy report",

            stores.to_csv(index=False),

            file_name="zippto_store_strategy.csv",

            mime="text/csv"

        )

    st.caption(

        "Recommendations are transparent decision rules, "
        "not predictions from a trained model. Thresholds "
        "are adjustable management assumptions. Store "
        "closure decisions require additional information "
        "about avoidable costs and customer displacement."

    )


# =========================================================
# MAIN PAGE
# =========================================================

def render(data):
    from dashboard.presentation import kpi_row, money, number, percent, insight, next_page, RED, TEAL, sign_colour
    from dashboard.city_map import render_city_map as interactive_map

    st.title("City intelligence")
    st.caption("Investigate geographic concentration and store-level performance. Map and KPI values follow all selected filters.")
    filters = render_filters(data["stores"])
    df = filter_orders(data["orders"], filters)
    if df.empty:
        st.info("No orders match the selected filters.")
        return
    cities = prepare_city_metrics(df)
    kpis = calculate_kpis(data["orders"], data["repeat"], filters)
    loss = cities.loss.sum()
    worst = cities.sort_values("loss",ascending=False).head(2)
    concentration = 100*worst.loss.sum()/loss if loss>0 else 0
    best = cities.loc[cities.margin_per_order.idxmax()]
    worst_per = cities.loc[cities.margin_per_order.idxmin()]
    kpi_row([
       ("Loss-making cities", f"{int((cities.total_margin<0).sum())} / {len(cities)}", "Within selected scope", RED if loss>0 else TEAL),
       ("Loss concentration",percent(concentration) if loss>0 else "N/A", " + ".join(worst.city) if loss>0 else "No negative city contribution",RED if loss>0 else TEAL),
       ("Best margin / order",best.city,money(best.margin_per_order),sign_colour(best.margin_per_order)),
       ("Worst margin / order",worst_per.city,money(worst_per.margin_per_order),sign_colour(worst_per.margin_per_order)),
    ])
    interactive_map(cities,df,data["stores"],filters)
    if loss>0:
        insight("Loss concentration",f'{", ".join(worst.city)} account for {concentration:.1f}% of city losses on {worst.order_share_pct.sum():.1f}% of selected orders.',"red")
    else:
        insight("Selected operations","No selected city has negative aggregate contribution.")
    regions, ledger, detail = st.tabs(["Regional comparisons","Full store-night ledger","Metrics and export"])
    with regions:
        left,right=st.columns(2)
        with left,st.container(border=True):
            st.subheader("City profitability")
            render_city_comparison(cities)
        with right,st.container(border=True):
            st.subheader("Demand and loss concentration")
            render_loss_concentration(cities)
        with st.expander("Demand vs profitability"):
            render_demand_profitability(cities)
    with ledger:
        if filters.hour_band!="Day":
            render_store_intelligence(data,filters)
        else:
            st.info("Select Night or All to investigate night-store economics.")
    with detail:
        from dashboard.presentation import health_kpis
        st.caption("Exact metrics for the selected city, hour band, week and experiment group.")
        columns=["city","orders","gross_gmv","net_gmv","aov","total_margin","margin_per_order","order_share_pct","loss_share_pct","on_time_pct","refund_rate"]
        export=cities[columns].sort_values("total_margin")
        with st.expander("Selected-scope KPIs and regional values"):
            health_kpis(kpis)
            compact_dataframe(export.round(2))
        st.download_button("Download regional performance report",export.to_csv(index=False),
                           file_name="zippto_regional_performance.csv",mime="text/csv")
    next_page("Continue to Unit Economics →","Financial Diagnosis")


def navigate_to_finance():
    st.session_state["navigation"]="Financial Diagnosis"
