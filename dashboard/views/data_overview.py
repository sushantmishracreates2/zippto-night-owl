import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.data_loader import load_report


def render(data):

    overview = data["overview"]
    tables = overview["tables"]
    cleaning = overview["cleaning_summary"]

    st.title("Data Overview")

    st.caption(
        "Understanding the analytical foundation "
        "behind the Night Owl investigation."
    )

    # =====================================================
    # DATASET KPIs
    # =====================================================

    st.subheader("Dataset at a glance")

    first = st.columns(3)
    second = st.columns(3)

    first[0].metric(
        "Raw transaction records",
        f"{int(cleaning['raw_order_rows']):,}"
    )

    first[1].metric(
        "Clean delivered orders",
        f"{tables['fact_orders']['rows']:,}"
    )

    first[2].metric(
        "Customers",
        f"{tables['dim_customers']['rows']:,}"
    )

    second[0].metric(
        "Stores",
        tables["dim_stores"]["rows"]
    )

    second[1].metric(
        "Riders",
        tables["dim_riders"]["rows"]
    )

    second[2].metric(
        "Observation period",
        f"{overview['total_weeks']} weeks"
    )

    st.divider()

    # =====================================================
    # OBSERVATION PERIOD
    # =====================================================

    st.subheader("Observation timeline")

    timeline = pd.DataFrame([

        {
            "Period": "Pre-launch",
            "Start": "2026-08-03",
            "End": "2026-09-28"
        },

        {
            "Period": "Post-launch",
            "Start": "2026-09-28",
            "End": "2026-11-23"
        }
    ])

    fig = px.timeline(
        timeline,
        x_start="Start",
        x_end="End",
        y="Period",
        color="Period",

        color_discrete_map={
            "Pre-launch": "#64748B",
            "Post-launch": "#0D9488"
        }
    )

    fig.update_layout(
        template="plotly_white",
        height=220,
        showlegend=False,
        xaxis_title=None,
        yaxis_title=None,
        margin=dict(l=10, r=10, t=15, b=10)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Night Owl launched on 28 September 2026. "
        "Night orders are placed from 00:00 up to, "
        "but not including, 04:00 IST."
    )

    st.divider()

    # =====================================================
    # CLEANING JOURNEY
    # =====================================================

    st.subheader("From raw records to reliable evidence")

    raw = int(cleaning["raw_order_rows"])

    duplicates = int(
        cleaning["total_duplicates_removed"]
    )

    tests = int(
        cleaning["test_rows_removed"]
    )

    cancelled = int(
        cleaning["clean_cancelled_rows"]
    )

    refunds = int(
        cleaning["clean_refund_rows"]
    )

    delivered = int(
        cleaning["clean_delivered_orders"]
    )

    fig = go.Figure(go.Waterfall(

        orientation="v",

        measure=[
            "absolute",
            "relative",
            "relative",
            "relative",
            "relative",
            "total"
        ],

        x=[
            "Raw records",
            "Duplicates",
            "Test orders",
            "Cancelled",
            "Refund rows",
            "Delivered orders"
        ],

        y=[
            raw,
            -duplicates,
            -tests,
            -cancelled,
            -refunds,
            0
        ],

        text=[
            f"{raw:,}",
            f"-{duplicates:,}",
            f"-{tests:,}",
            f"-{cancelled:,}",
            f"-{refunds:,}",
            f"{delivered:,}"
        ],

        textposition="outside",

        decreasing={
            "marker": {"color": "#DC2626"}
        },

        totals={
            "marker": {"color": "#0D9488"}
        },

        connector={
            "line": {"color": "#94A3B8"}
        }
    ))

    fig.update_layout(
        template="plotly_white",
        height=430,
        showlegend=False,
        yaxis_title="Transaction records",
        margin=dict(t=40, b=20)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.info(
        "Cancelled orders and refund records are "
        "preserved in separate analytical tables. "
        "Refund amounts are linked to their original "
        "delivered orders for net GMV calculations."
    )

    # =====================================================
    # CLEANING AUDIT
    # =====================================================

    st.subheader("Data quality audit")

    audit = load_report(
        "data_quality_audit.csv"
    )

    st.dataframe(
        audit,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download data quality audit",
        audit.to_csv(index=False),
        file_name="zippto_data_quality_audit.csv",
        mime="text/csv"
    )

    st.divider()

    # =====================================================
    # DATASET EXPLORER
    # =====================================================

    st.subheader("Analytical dataset explorer")

    inventory = pd.DataFrame([

        {
            "Table": name,
            "Records": details["rows"],
            "Attributes": details["columns"]
        }

        for name, details in tables.items()
    ])

    st.dataframe(
        inventory,
        hide_index=True,
        use_container_width=True
    )

    selected = st.selectbox(
        "Explore table schema",
        list(tables.keys())
    )

    details = tables[selected]

    left, right = st.columns(2)

    left.metric(
        "Records",
        f"{details['rows']:,}"
    )

    right.metric(
        "Attributes",
        details["columns"]
    )

    st.dataframe(
        pd.DataFrame(details["schema"]),
        hide_index=True,
        use_container_width=True
    )

    # =====================================================
    # COST CONFIGURATION
    # =====================================================

    st.divider()

    st.subheader("Financial assumptions")

    costs = overview["cost_configuration"]

    columns = st.columns(3)

    columns[0].metric(
        "Merchandise margin",
        f"{costs['gross_margin_on_goods'] * 100:.0f}%"
    )

    columns[1].metric(
        "Packaging per order",
        f"₹{costs['packaging_cost_per_order']:,.0f}"
    )

    columns[2].metric(
        "Store cost per night",
        f"₹{costs['night_store_cost_per_store_per_night_inr']:,.0f}"
    )

    st.latex(
        r"\text{Net Revenue}"
        r"=0.22(\text{GMV}-\text{Discount})"
        r"+\text{Delivery Fee}"
    )

    st.caption(
        "Financial assumptions follow the supplied "
        "case-study cost configuration."
    )

    # =====================================================
    # BUSINESS QUESTION EXPLORER
    # =====================================================

    st.divider()

    st.subheader("Business question explorer")

    st.caption(
        "All twelve mandatory business questions, "
        "their calculated answers and reproducible "
        "SQL queries."
    )

    answers = load_report(
        "business_answers.csv"
    )

    st.dataframe(
        answers.drop(
            columns=["sql_query"],
            errors="ignore"
        ),
        hide_index=True,
        use_container_width=True
    )

    selected_question = st.selectbox(
        "Select a business question",
        list(range(1, len(answers) + 1))
    )

    row = answers.iloc[selected_question - 1]

    st.markdown("#### Calculated result")

    st.write(row["answer"])

    with st.expander("View SQL query"):

        st.code(
            row["sql_query"],
            language="sql"
        )

    st.download_button(
        "Download all business answers and queries",
        answers.to_csv(index=False),
        file_name="zippto_business_answers.csv",
        mime="text/csv"
    )

    # =====================================================
    # VALIDATION
    # =====================================================

    st.divider()

    st.subheader("Analytical verification")

    verification = load_report(
        "analysis_verification.csv"
    )

    dashboard_validation = pd.read_csv(
        "dashboard_data/dashboard_validation.csv"
    )

    left, right = st.columns(2)

    left.metric(
        "Independent analytical checks",
        len(verification)
    )

    right.metric(
        "Dashboard extraction checks passed",
        int(dashboard_validation["passed"].sum())
    )

    with st.expander(
        "Independent analytical verification"
    ):

        st.dataframe(
            verification,
            hide_index=True,
            use_container_width=True
        )

    with st.expander(
        "Dashboard extraction verification"
    ):

        st.dataframe(
            dashboard_validation,
            hide_index=True,
            use_container_width=True
        )

    # =====================================================
    # CONCLUSION
    # =====================================================

    st.divider()

    st.subheader("Investigation conclusion")

    st.success(
        "The delivered-order dataset has been cleaned, "
        "reconciled and validated against the available "
        "source records and analytical benchmarks."
    )

    st.write(
        "We can now investigate the financial "
        "sustainability of night operations using "
        "a consistent analytical foundation."
    )

    st.button(
        "Continue to Business Health →",
        type="primary",
        on_click=navigate_to_business
    )


def navigate_to_business():

    st.session_state["navigation"] = "Business Health"