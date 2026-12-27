import json
from pathlib import Path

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
from dashboard.kpi_engine import calculate_kpis
from dashboard.data_loader import load_report


ROOT = Path(__file__).resolve().parents[2]

TEAL = "#0D9488"
RED = "#DC2626"
NAVY = "#0F172A"
SLATE = "#64748B"
AMBER = "#D97706"


# =========================================================
# REPORT LOADING
# =========================================================

@st.cache_data
def load_experiment_reports():

    folder = ROOT / "reports" / "experiment"

    reports = {}

    for path in folder.glob("*.csv"):

        reports[path.stem] = pd.read_csv(path)

    with open(
        folder / "experiment_summary.json",
        encoding="utf-8"
    ) as file:

        reports["summary"] = json.load(file)

    return reports


def resolve_column(df, *candidates):

    for column in candidates:

        if column in df.columns:
            return column

    return None


def show_report(reports, name, title):

    if name not in reports:

        st.warning(f"Missing report: {name}.csv")
        return

    with st.expander(title):

        compact_dataframe(
            reports[name],
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            f"Download {title}",
            reports[name].to_csv(index=False),
            file_name=f"{name}.csv",
            mime="text/csv",
            key=f"download_{name}"
        )


# =========================================================
# FILTERED BUSINESS KPIs
# =========================================================

def render_filtered_kpis(data):

    st.subheader("Customer and business performance")

    filters = render_filters(data["stores"])

    kpis = calculate_kpis(
        data["orders"],
        data["repeat"],
        filters
    )

    first = st.columns(3)
    second = st.columns(3)

    first[0].metric(
        "Delivered orders",
        f"{kpis['orders']:,}"
    )

    first[1].metric(
        "Gross GMV",
        format_currency(kpis["gross_gmv"])
    )

    first[2].metric(
        "Average order value",
        format_currency(kpis["aov"])
    )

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

    st.caption(
        "These six KPIs follow the operational filters. "
        "The experimental analysis below uses the "
        "complete randomised population."
    )


# =========================================================
# EXPERIMENT DESIGN
# =========================================================

def render_experiment_design(summary):

    st.subheader("How was the experiment designed?")

    st.write(
        "Customers were randomly assigned to either "
        "standard night delivery pricing or free "
        "night delivery for eight weeks."
    )

    columns = st.columns(3)

    columns[0].metric(
        "Assigned customers",
        f"{summary['assigned_customers']:,}"
    )

    columns[1].metric(
        "Experiment duration",
        "8 weeks"
    )

    columns[2].metric(
        "Treatment fee",
        "₹0"
    )

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.markdown("### Control group")

            st.metric(
                "Assigned customers",
                f"{summary['control_users']:,}"
            )

            st.write("Standard night delivery fee: ₹25")

            st.write(
                "Provides the reference against which "
                "the treatment is evaluated."
            )

    with right:

        with st.container(border=True):

            st.markdown("### Free delivery group")

            st.metric(
                "Assigned customers",
                f"{summary['treatment_users']:,}"
            )

            st.write("Night delivery fee: ₹0")

            st.write(
                "Tests whether removing delivery fees "
                "increases customer engagement."
            )

    st.info(
        "Intention-to-treat analysis includes every "
        "assigned customer, including those with "
        "zero delivered night orders."
    )


# =========================================================
# RANDOMISATION AUDIT
# =========================================================

def render_randomisation(reports):

    st.subheader("Can we trust the experiment?")

    summary = reports["summary"]

    left, right = st.columns(2)

    left.metric(
        "Sample ratio mismatch p-value",
        f"{summary['srm_p_value']:.4f}"
    )

    right.metric(
        "City assignment balance p-value",
        f"{summary['city_balance_p_value']:.4f}"
    )

    if (
        summary["srm_p_value"] >= 0.05
        and summary["city_balance_p_value"] >= 0.05
    ):

        st.success(
            "No statistically significant sample "
            "ratio mismatch or city assignment "
            "imbalance was detected."
        )

    else:

        st.warning(
            "Potential randomisation imbalance "
            "requires investigation."
        )

    baseline = reports.get("baseline_balance")

    if baseline is not None:

        smd_column = resolve_column(
            baseline,
            "smd",
            "SMD",
            "standardized_mean_difference",
            "standardised_mean_difference"
        )

        metric_column = resolve_column(
            baseline,
            "metric",
            "variable",
            "feature"
        )

        if smd_column and metric_column:

            fig = px.bar(
                baseline,
                x=smd_column,
                y=metric_column,
                orientation="h"
            )

            fig.update_traces(
                marker_color=TEAL
            )

            for threshold in [-0.1, 0.1]:

                fig.add_vline(
                    x=threshold,
                    line_dash="dash",
                    line_color=RED
                )

            fig.update_layout(
                template="plotly_white",
                height=300,
                xaxis_title="Standardised mean difference",
                yaxis_title=None
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    show_report(
        reports,
        "randomisation_checks",
        "Randomisation checks"
    )

    show_report(
        reports,
        "baseline_balance",
        "Pre-launch customer balance"
    )

    show_report(
        reports,
        "city_assignment_balance",
        "City assignment balance"
    )

    show_report(
        reports,
        "delivery_fee_audit",
        "Treatment compliance audit"
    )

    st.caption(
        "Balance checks increase confidence in "
        "randomisation but do not prove that "
        "every possible confounder is absent."
    )


# =========================================================
# EXPERIMENT OUTCOMES
# =========================================================

def render_outcomes(reports):

    st.subheader("Did free delivery work?")

    summary = reports["summary"]

    first = st.columns(2)

    first[0].metric(
        "Estimated incremental orders",
        f"{summary['estimated_incremental_orders']:,.0f}"
    )

    with first[1]:

        financial_metric(
            "Estimated variable margin impact",
            summary["estimated_incremental_variable_margin"]
        )

    st.warning(
        "Free delivery increased order frequency, "
        "but the additional orders did not compensate "
        "for the contribution sacrificed through "
        "delivery fee waivers."
    )

    show_report(
        reports,
        "group_metrics",
        "Complete treatment and control metrics"
    )


# =========================================================
# STATISTICAL EVIDENCE
# =========================================================

def render_statistical_evidence(reports):

    st.subheader("Which effects are statistically significant?")

    tests = reports.get("hypothesis_tests")

    if tests is None:

        st.warning("Hypothesis test report unavailable.")
        return

    with st.expander("Full hypothesis tests, confidence intervals and adjusted p-values"):
        compact_dataframe(tests)
        st.download_button("Download statistical evidence",tests.to_csv(index=False),
                           file_name="zippto_hypothesis_tests.csv",mime="text/csv")

    metric_column = resolve_column(
        tests,
        "metric",
        "Metric",
        "outcome"
    )

    effect_column = resolve_column(
        tests,
        "absolute_difference",
        "difference",
        "effect",
        "effect_size"
    )

    lower_column = resolve_column(
        tests,
        "ci_lower",
        "ci_low",
        "lower_ci"
    )

    upper_column = resolve_column(
        tests,
        "ci_upper",
        "ci_high",
        "upper_ci"
    )

    if all([
        metric_column,
        effect_column,
        lower_column,
        upper_column
    ]):

        selected = st.selectbox(
            "Explore treatment effect",
            tests[metric_column].tolist()
        )

        row = tests.loc[
            tests[metric_column] == selected
        ].iloc[0]

        effect = float(row[effect_column])
        lower = float(row[lower_column])
        upper = float(row[upper_column])

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=[effect],
            y=[selected],
            mode="markers",
            marker=dict(
                size=14,
                color=TEAL if effect >= 0 else RED
            ),
            error_x=dict(
                type="data",
                symmetric=False,
                array=[max(0, upper - effect)],
                arrayminus=[max(0, effect - lower)],
                thickness=3,
                width=10
            )
        ))

        fig.add_vline(
            x=0,
            line_dash="dash",
            line_color=SLATE
        )

        fig.update_layout(
            template="plotly_white",
            height=240,
            xaxis_title="Treatment minus control",
            showlegend=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.caption(
            "The confidence interval is expressed "
            "in the selected metric's original units."
        )

    st.markdown("""
**Interpretation of the validated primary tests**

- Night order frequency increased significantly.
- Variable contribution per assigned customer decreased significantly.
- No statistically significant conversion or AOV improvement was detected.
- No statistically significant daytime frequency improvement was detected.
""")

    st.caption(
        "Primary hypothesis tests use Holm-adjusted "
        "p-values. Failure to detect significance "
        "does not establish that the true effect is zero."
    )


# =========================================================
# NOVELTY EFFECT
# =========================================================

def render_novelty(reports):

    st.subheader("Is the growth effect sustainable?")

    weekly = reports.get("weekly_lift")

    if weekly is not None:

        week_column = resolve_column(
            weekly,
            "experiment_week",
            "week",
            "week_number"
        )

        lift_column = resolve_column(
            weekly,
            "lift_pct",
            "frequency_lift_pct",
            "relative_lift_pct",
            "weekly_lift_pct"
        )

        if week_column and lift_column:

            weekly = weekly.sort_values(week_column)

            fig = px.line(
                weekly,
                x=week_column,
                y=lift_column,
                markers=True
            )

            fig.update_traces(
                line=dict(color=TEAL, width=4),
                marker=dict(size=9)
            )

            fig.add_hline(
                y=0,
                line_dash="dash",
                line_color=SLATE
            )

            fig.update_layout(
                template="plotly_white",
                height=400,
                xaxis_title="Experiment week",
                yaxis_title="Frequency lift (%)"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            left, right = st.columns(2)

            left.metric(
                "Initial weekly lift",
                f"{weekly[lift_column].iloc[0]:.2f}%"
            )

            right.metric(
                "Final weekly lift",
                f"{weekly[lift_column].iloc[-1]:.2f}%"
            )

        else:

            compact_dataframe(
                weekly,
                hide_index=True
            )

    show_report(
        reports,
        "novelty_effect_test",
        "Early versus late treatment effect test"
    )

    st.warning(
        "The observed treatment effect declined "
        "substantially over the eight-week period. "
        "The supplementary early-versus-late test "
        "supports a decline in treatment effectiveness."
    )

    st.caption(
        "The experiment does not observe customer "
        "behaviour after subsidy withdrawal. "
        "Permanent habit formation remains unproven."
    )


# =========================================================
# CUSTOMER RETENTION
# =========================================================

def render_retention(reports):

    st.subheader("Are customers returning?")

    repeat = reports.get("repeat_behaviour_test")

    if repeat is not None:

        r=repeat.iloc[0]
        st.markdown(f'**ITT repeat effect: {r.difference_percentage_points:+.2f} percentage points** '
                    f'(95% CI {r.ci_lower:+.2f} to {r.ci_upper:+.2f} pp).')
        with st.expander("Full repeat-behaviour test"):
            compact_dataframe(repeat.round(4))

    retention = reports.get("customer_retention")

    if retention is not None:

        cohort = resolve_column(
            retention,
            "cohort_week",
            "first_night_week",
            "first_order_week"
        )

        age = resolve_column(
            retention,
            "weeks_since_first",
            "weeks_since_first_order",
            "week_offset",
            "cohort_age",
            "relative_week"
        )

        rate = resolve_column(
            retention,
            "retention_rate_pct",
            "retention_pct"
        )

        if cohort and age and rate:

            heatmap = retention.copy()

            if "experiment_group" in heatmap.columns:

                group = st.selectbox(
                    "Retention cohort group",
                    heatmap["experiment_group"]
                    .dropna()
                    .unique()
                    .tolist()
                )

                heatmap = heatmap.loc[
                    heatmap["experiment_group"] == group
                ]

            # Only pivot when each cohort-age pair is unique.
            if not heatmap.duplicated([cohort, age]).any():

                matrix = heatmap.pivot(
                    index=cohort,
                    columns=age,
                    values=rate
                )

                fig = px.imshow(
                    matrix,
                    text_auto=".1f",
                    color_continuous_scale="Teal",
                    zmin=0,
                    zmax=100,
                    aspect="auto"
                )

                fig.update_layout(
                    height=420,
                    xaxis_title="Weeks since first night order",
                    yaxis_title="Acquisition cohort"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

    show_report(
        reports,
        "customer_retention",
        "Complete customer retention cohorts"
    )

    st.info(
        "The supplementary intention-to-treat analysis "
        "found an increase in the probability of "
        "becoming a repeat night customer. However, "
        "repeated purchases during the subsidy period "
        "are not proof of permanent habit formation."
    )


# =========================================================
# BONUS: DAYTIME ORDERING IMPACT
# =========================================================

def render_daytime_impact(reports):

    st.subheader("Does night engagement improve daytime sales?")

    impact = reports.get("daytime_ordering_impact")

    if impact is not None:

        required = {
            "night_user",
            "pre_day_orders_per_user",
            "post_day_orders_per_user"
        }

        if required.issubset(impact.columns):

            chart = impact.copy()

            chart["Customer segment"] = np.where(
                chart["night_user"]
                .astype(str)
                .str.lower()
                .isin(["true", "1", "1.0"]),
                "Night users",
                "Non-night users"
            )

            chart = chart.melt(
                id_vars="Customer segment",
                value_vars=[
                    "pre_day_orders_per_user",
                    "post_day_orders_per_user"
                ],
                var_name="Period",
                value_name="Day orders per customer"
            )

            chart["Period"] = chart["Period"].map({
                "pre_day_orders_per_user": "Pre-launch",
                "post_day_orders_per_user": "Post-launch"
            })

            fig = px.bar(
                chart,
                x="Customer segment",
                y="Day orders per customer",
                color="Period",
                barmode="group",
                text_auto=".3f",
                color_discrete_map={
                    "Pre-launch": SLATE,
                    "Post-launch": TEAL
                }
            )

            fig.update_layout(
                template="plotly_white",
                height=380
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    show_report(
        reports,
        "daytime_ordering_impact",
        "Observational daytime ordering analysis"
    )

    show_report(
        reports,
        "daytime_spillover_test",
        "Randomised daytime spillover test"
    )

    st.warning(
        "No statistically significant positive "
        "daytime spillover was detected in the "
        "randomised supplementary analysis."
    )

    st.caption(
        "Night users and non-night users are "
        "self-selected groups. Their observed "
        "differences must not be interpreted "
        "as causal treatment effects."
    )


# =========================================================
# INCENTIVE SIMULATOR
# =========================================================

def render_incentive_simulator(data, summary):

    st.subheader("Can we design a better delivery incentive?")

    st.caption(
        "Illustrative eight-week treatment scenario. "
        "Demand response is a user assumption, "
        "not an estimated price elasticity."
    )

    orders = data["orders"].copy()

    night = orders.loc[
        (orders["hour_band"] == "Night")
        & (orders["week_number"].between(9, 16))
    ]

    required = {
        "experiment_group",
        "orders",
        "net_revenue",
        "rider_cost",
        "packaging_cost"
    }

    if not required.issubset(night.columns):

        st.warning(
            "Incentive simulator requires the "
            "order-count and financial aggregate columns."
        )

        return

    control = night.loc[
        night["experiment_group"] == "control"
    ]

    treatment = night.loc[
        night["experiment_group"] == "free_delivery"
    ]

    control_orders = control["orders"].sum()
    treatment_orders = treatment["orders"].sum()

    if control_orders <= 0 or treatment_orders <= 0:
        return

    control_margin = (
        control["net_revenue"].sum()
        - control["rider_cost"].sum()
        - control["packaging_cost"].sum()
    )

    treatment_margin = (
        treatment["net_revenue"].sum()
        - treatment["rider_cost"].sum()
        - treatment["packaging_cost"].sum()
    )

    n_control = summary["control_users"]
    n_treatment = summary["treatment_users"]

    counterfactual_orders = (
        control_orders / n_control * n_treatment
    )

    counterfactual_margin = (
        control_margin / n_control * n_treatment
    )

    fee_free_unit_margin = (
        treatment_margin / treatment_orders
    )

    left, right = st.columns(2)

    with left:

        fee = st.slider(
            "Proposed delivery fee (₹)",
            0, 25, 0, 1,
            key="growth_fee"
        )

    with right:

        lift = st.slider(
            "Assumed frequency lift over control (%)",
            -20.0,
            80.0,
            float(summary["frequency_lift_pct"]),
            0.5,
            key="growth_assumed_lift"
        )

    projected_orders = (
        counterfactual_orders * (1 + lift / 100)
    )

    projected_unit_margin = (
        fee_free_unit_margin + fee
    )

    projected_margin = (
        projected_orders * projected_unit_margin
    )

    incremental_margin = (
        projected_margin - counterfactual_margin
    )

    incremental_orders = (
        projected_orders - counterfactual_orders
    )

    first = st.columns(3)

    first[0].metric(
        "Projected orders",
        f"{projected_orders:,.0f}"
    )

    first[1].metric(
        "Incremental orders",
        f"{incremental_orders:+,.0f}"
    )

    with first[2]:

        financial_metric(
            "Incremental variable contribution",
            incremental_margin
        )

    if projected_unit_margin > 0:

        required_orders = (
            counterfactual_margin
            / projected_unit_margin
        )

        required_lift = (
            required_orders
            / counterfactual_orders - 1
        ) * 100

        st.metric(
            "Required frequency lift to match control",
            f"{required_lift:.2f}%"
        )

    fig = go.Figure(go.Bar(
        x=[
            "Control counterfactual",
            "Observed free delivery",
            "Proposed scenario"
        ],
        y=[
            counterfactual_margin,
            treatment_margin,
            projected_margin
        ],
        marker_color=[
            SLATE,
            RED,
            TEAL
        ],
        text=[
            format_currency(counterfactual_margin),
            format_currency(treatment_margin),
            format_currency(projected_margin)
        ],
        textposition="outside"
    ))

    fig.update_layout(
        template="plotly_white",
        height=400,
        yaxis_title="Variable contribution (₹)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    if incremental_margin >= 0:

        st.success(
            "The proposed scenario matches or "
            "exceeds control contribution under "
            "the selected demand assumption."
        )

    else:

        st.warning(
            "The proposed scenario remains less "
            "profitable than the control counterfactual."
        )

    st.caption(
        "The simulation holds basket composition "
        "and variable costs constant. It excludes "
        "shared fixed store costs and does not "
        "predict actual demand at untested fees."
    )


# =========================================================
# GROWTH RECOMMENDATIONS
# =========================================================

def render_recommendations():

    st.subheader("What should the Growth team do next?")

    recommendations = pd.DataFrame([

        {
            "Proposed strategy":
                "Replace blanket free delivery",

            "Rationale":
                "Observed frequency growth did not "
                "offset lost variable contribution.",

            "Next experiment":
                "Randomise ₹0, ₹10, ₹15 and ₹25 fees.",

            "Primary success metric":
                "Variable contribution per assigned user"
        },

        {
            "Proposed strategy":
                "Target first-time night customers",

            "Rationale":
                "Avoid repeatedly subsidising customers "
                "who would purchase without incentives.",

            "Next experiment":
                "First-order waiver versus standard fee.",

            "Primary success metric":
                "Incremental repeat users and contribution"
        },

        {
            "Proposed strategy":
                "Minimum basket incentives",

            "Rationale":
                "Higher merchandise contribution may "
                "help recover delivery costs.",

            "Next experiment":
                "Test fee waivers above basket thresholds.",

            "Primary success metric":
                "Contribution per assigned user"
        },

        {
            "Proposed strategy":
                "Measure post-subsidy retention",

            "Rationale":
                "Observed treatment lift declined "
                "during the experiment.",

            "Next experiment":
                "Randomised subsidy withdrawal with "
                "a four-week follow-up.",

            "Primary success metric":
                "Post-withdrawal purchase frequency"
        },

        {
            "Proposed strategy":
                "Regional incentive targeting",

            "Rationale":
                "Financial performance differs "
                "substantially across cities.",

            "Next experiment":
                "City-stratified incentive trials.",

            "Primary success metric":
                "Incremental contribution by city"
        }

    ])

    with st.expander("Detailed Growth recommendations and success metrics"):
        compact_dataframe(recommendations)
        st.download_button(
            "Download growth strategy recommendations",
            recommendations.to_csv(index=False),
            file_name="zippto_growth_strategy.csv",
            mime="text/csv"
        )

    st.info(
        "The Growth team's objective remains valid, "
        "but future experiments should optimise "
        "incremental contribution and sustainable "
        "retention rather than order volume alone."
    )


# =========================================================
# MAIN PAGE
# =========================================================

def render(data):
    from dashboard.presentation import kpi_row, money, number, chart, insight, next_page, RED, TEAL, BLUE, health_kpis
    st.title("Growth & experiment")
    st.caption("Understand the causal effect of the fee waiver — not just correlations.")
    try:
        reports=load_experiment_reports()
    except (FileNotFoundError,ValueError) as error:
        st.error(f"Unable to load experiment reports: {error}");return
    summary=reports["summary"]
    groups=reports["group_metrics"].set_index("experiment_group")
    weekly=reports["weekly_lift"].sort_values("experiment_week")
    effect=groups.loc["free_delivery","variable_margin_per_user"]-groups.loc["control","variable_margin_per_user"]
    st.caption("Full-population experiment · all 42,000 assigned users and eight launch weeks. Operational filters in the tab below do not alter these tests.")
    kpi_row([
      ("Assigned users",number(summary["assigned_customers"]),f'{summary["control_users"]:,} control · {summary["treatment_users"]:,} free'),
      ("Night frequency lift",f'{summary["frequency_lift_pct"]:+.2f}%',f'95% CI {summary["frequency_lift_ci_lower"]:+.2f}% to {summary["frequency_lift_ci_upper"]:+.2f}%',TEAL),
      ("Variable CM / user",money(effect),"Treatment minus control",RED),
      ("Week 8 lift",f'{weekly.lift_pct.iloc[-1]:+.2f}%',f'Week 1: {weekly.lift_pct.iloc[0]:+.2f}%',RED)
    ])
    left,right=st.columns([1.4,1])
    with left,st.container(border=True):
        st.subheader("The promotion's novelty effect")
        st.caption("Weekly treatment lift in night orders per assigned customer")
        fig=px.line(weekly,x="experiment_week",y="lift_pct",markers=True,color_discrete_sequence=[TEAL])
        fig.add_hline(y=0,line_dash="dot",line_color=BLUE)
        chart(fig,"growth_primary_lift",280,xaxis_title="Launch week",yaxis_title="Frequency lift (%)")
    with right,st.container(border=True):
        st.subheader("Randomised experiment readout")
        tests=reports["hypothesis_tests"].set_index("metric")
        outcomes=[
            ("Night conversion rate (%)","Conversion","pp"),
            ("Night average order value","Basket value","₹"),
            ("Day orders per assigned user","Daytime frequency","orders/user"),
        ]
        for metric,label,unit in outcomes:
            row=tests.loc[metric]
            effect=float(row.absolute_difference)
            significant=str(row.significant_after_holm).lower() in ("true","1","1.0")
            value=f"{effect:+.3f} {unit}" if unit=="orders/user" else f"{effect:+.2f} {unit}"
            insight(label, f"{value} · {'Statistically significant' if significant else 'Not statistically significant'}",
                    "teal" if significant and effect>0 else "amber")
        st.caption(f'Randomisation checks: SRM p={summary["srm_p_value"]:.3f}; city balance p={summary["city_balance_p_value"]:.3f}. Full Holm-adjusted results are in Statistical evidence.')
    left,right=st.columns(2)
    with left,st.container(border=True):
        st.subheader("Returning after the first night order")
        retention=reports.get("customer_retention")
        if retention is not None:
            first=retention.loc[retention.cohort_week.eq(1)].sort_values("weeks_since_first_order")
            fig=px.line(first,x="weeks_since_first_order",y="retention_rate_pct",color="experiment_group",markers=True,
                        color_discrete_map={"control":BLUE,"free_delivery":TEAL})
            chart(fig,"growth_primary_retention",250,xaxis_title="Weeks since first night order",yaxis_title="Retention (%)")
            st.caption("Week 1 entrant cohort · within experiment, not post-subsidy retention.")
    with right,st.container(border=True):
        st.subheader("Growth is not yet durable")
        repeat=reports.get("repeat_behaviour_test")
        if repeat is not None and not repeat.empty:
            r=repeat.iloc[0]
            insight("Repeat signal",f'ITT repeat rate: {r.control_repeat_rate_pct:.2f}% control → {r.treatment_repeat_rate_pct:.2f}% free delivery.')
        insight("Cost of engagement",f'Variable contribution/user changed from {money(groups.loc["control","variable_margin_per_user"])} to {money(groups.loc["free_delivery","variable_margin_per_user"])}.',"red")
        insight("Uncertainty","Post-subsidy retention has not been observed; daytime spillover was not statistically significant.","amber")
    operational, design, inference, retention, simulator=st.tabs(["Operational KPIs","Randomisation & outcomes","Statistical evidence","Retention & daytime","Incentive simulator"])
    with operational:
        filters=render_filters(data["stores"])
        health_kpis(calculate_kpis(data["orders"],data["repeat"],filters))
        st.caption("Only the operational KPIs above follow the filters. All causal results use the original assignment.")
    with design:
        render_experiment_design(summary)
        render_randomisation(reports)
        render_outcomes(reports)
    with inference:
        render_statistical_evidence(reports)
        show_report(reports,"novelty_effect_test","Early versus late treatment effect test")
        st.caption("The weekly novelty chart is above. The formal early-versus-late test assesses the decay in the treatment effect.")
    with retention:
        render_retention(reports)
        render_daytime_impact(reports)
    with simulator:
        render_incentive_simulator(data,summary)
        render_recommendations()
    next_page("Continue to Strategy & Forecast →","Strategy & Forecasting Lab")

def navigate_to_strategy():
    st.session_state["navigation"]="Strategy & Forecasting Lab"
