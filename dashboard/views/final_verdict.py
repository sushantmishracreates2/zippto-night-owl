import pandas as pd
import streamlit as st

from dashboard.components import financial_metric


def render(data):

    st.title("Final Verdict")

    st.caption(
        "Executive decision brief for Zippto leadership"
    )

    ledger = data["store_nights"]

    margin = ledger["contribution_margin"].sum()

    orders = ledger["night_orders"].sum()

    variable = ledger["variable_margin"].sum()

    fixed = ledger["fixed_store_cost"].sum()

    st.markdown(
        "## Restructure Night Owl"
    )

    st.write(
        "Do not continue the current blanket-subsidy "
        "model unchanged. Preserve promising operations "
        "while testing targeted restructuring."
    )

    columns = st.columns(3)

    with columns[0]:

        financial_metric(
            "Night contribution",
            margin
        )

    with columns[1]:

        financial_metric(
            "Variable contribution",
            variable
        )

    with columns[2]:

        financial_metric(
            "Margin per order",
            margin / orders
        )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("The CFO is correct")

        st.write(
            "Current night operations generate negative "
            "contribution after fixed operating costs."
        )

        st.write(
            "The free-delivery experiment also reduced "
            "variable contribution per assigned customer."
        )

    with right:

        st.subheader("Growth is partially correct")

        st.write(
            "Free delivery increased night order "
            "frequency and repeat purchasing probability."
        )

        st.write(
            "However, the treatment effect weakened "
            "over time and permanent habit formation "
            "has not been demonstrated."
        )

    st.divider()

    st.subheader("Regional operating strategy")

    cities = (
        ledger.groupby("city", as_index=False)
        .agg(
            orders=("night_orders", "sum"),
            contribution=("contribution_margin", "sum"),
            variable_margin=("variable_margin", "sum"),
            fixed_cost=("fixed_store_cost", "sum")
        )
    )

    cities["margin_per_order"] = (
        cities["contribution"] / cities["orders"]
    )

    recommendations = {
        "Bengaluru": "Retain and optimise",
        "Mumbai": "Conditional continuation",
        "Gurugram": "Restructure and review stores",
        "Hyderabad": "Evaluate selective suspension"
    }

    cities["recommendation"] = (
        cities["city"].map(recommendations)
    )

    st.dataframe(
        cities.round(2),
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    st.subheader("Four-week management action plan")

    plan = pd.DataFrame([

        {
            "Week": 1,
            "Action":
                "Audit store costs and discontinue "
                "blanket subsidies through a controlled test.",
            "Owner": "Finance + Growth",
            "Success metric":
                "Contribution per assigned customer"
        },

        {
            "Week": 2,
            "Action":
                "Pilot shorter operating hours and "
                "selective store restructuring.",
            "Owner": "Operations",
            "Success metric":
                "Avoidable cost savings and retained demand"
        },

        {
            "Week": 3,
            "Action":
                "Test targeted incentives and "
                "minimum basket requirements.",
            "Owner": "Growth",
            "Success metric":
                "Incremental variable contribution"
        },

        {
            "Week": 4,
            "Action":
                "Review pilot performance and "
                "decide which operations to retain.",
            "Owner": "Leadership",
            "Success metric":
                "Total contribution and customer retention"
        }

    ])

    st.dataframe(
        plan,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Decision guardrails")

    st.markdown("""
- Do not expand night operations before demonstrating
  sustainable contribution.
- Evaluate store closure using genuinely avoidable costs.
- Measure customer retention after subsidy withdrawal.
- Monitor service quality, refunds and daytime demand.
- Treat forecasts as conditional estimates rather than
  guaranteed future outcomes.
""")

    st.subheader("Remaining risks")

    st.markdown("""
1. Only eight post-launch weeks are available.
2. Actual store closure savings are unknown.
3. Customer displacement between stores is not modelled.
4. Demand response to alternative delivery fees is unknown.
5. Post-subsidy retention has not been observed.
""")

    st.download_button(
        "Download management action plan",
        plan.to_csv(index=False),
        file_name="zippto_management_action_plan.csv",
        mime="text/csv"
    )

    st.divider()

    st.button(
        "Explore Ask Zippto →",
        type="primary",
        on_click=lambda: st.session_state.update(
            navigation="Ask Zippto"
        )
    )