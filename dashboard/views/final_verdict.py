"""Executive brief built from the complete store-night ledger and verified reports."""
from html import escape

import pandas as pd
import streamlit as st

from dashboard.data_loader import load_report
from dashboard.presentation import kpi_row, money, next_page, RED, TEAL


def decision_evidence(ledger, results, weekly, forecast):
    """Aggregate the evidence once; keep policy recommendations separate."""
    cities = ledger.groupby("city", as_index=False).agg(
        orders=("night_orders", "sum"),
        contribution=("contribution_margin", "sum"),
        variable_margin=("variable_margin", "sum"),
        fixed_cost=("fixed_store_cost", "sum"),
    )
    cities["margin_per_order"] = cities.contribution / cities.orders
    losses = cities.assign(loss=-cities.contribution.clip(upper=0))
    losses = losses.loc[losses.loss.gt(0)].sort_values("loss", ascending=False)
    top_two = losses.head(2)
    results = results.set_index("experiment_group")
    control = results.loc["control"]
    treatment = results.loc["free_delivery"]
    weekly = weekly.sort_values("experiment_week")
    return {
        "cities": cities,
        "orders": ledger.night_orders.sum(),
        "margin": ledger.contribution_margin.sum(),
        "variable": ledger.variable_margin.sum(),
        "fixed": ledger.fixed_store_cost.sum(),
        "concentration": top_two.loss.sum() / losses.loss.sum() * 100 if not losses.empty else 0,
        "loss_cities": " + ".join(top_two.city) or "No loss-making cities",
        "lift": (treatment.orders_per_assigned_user / control.orders_per_assigned_user - 1) * 100,
        "variable_effect": treatment.variable_margin_per_user - control.variable_margin_per_user,
        "repeat_effect_pp": 100 * (treatment.repeat_users / treatment.assigned_users - control.repeat_users / control.assigned_users),
        "first_lift": weekly.lift_pct.iloc[0],
        "last_lift": weekly.lift_pct.iloc[-1],
        "forecast_margin": forecast.forecast_contribution.sum(),
    }


def render(data):
    st.title("Executive decision")
    st.caption("Eight-week post-launch review · 28 September – 22 November 2026 · All four cities")

    ledger = data["store_nights"]
    e = decision_evidence(
        ledger,
        load_report("experiment/group_metrics.csv"),
        load_report("experiment/weekly_lift.csv"),
        load_report("forecasting/daily_forecast.csv"),
    )
    cities = e["cities"]
    margin_per_order = e["margin"] / e["orders"]

    st.html("""
        <div class="exec-head">
          <div>
            <div class="exec-eyebrow">Recommendation to leadership</div>
            <h2>Retain selectively. Restructure before expanding.</h2>
            <div class="exec-sub">Replace the blanket fee waiver with controlled tests; review
            loss-making store-nights city by city. The evidence supports neither an unchanged
            rollout nor immediate closure across all four cities.</div>
          </div>
          <div class="exec-status">Expansion on hold</div>
        </div>
    """)

    kpi_row([
        ("Night contribution", money(e["margin"]),
         f"{money(margin_per_order)} per delivered order", RED),
        ("Loss concentration", f'{e["concentration"]:.1f}%',
         e["loss_cities"], RED),
        ("Frequency lift", f'{e["lift"]:+.2f}%',
         f'Week 8 estimate: {e["last_lift"]:+.2f}%', TEAL),
    ])

    # Two stakeholders, two clearly distinguished claims and interpretations.
    left, right = st.columns(2)
    with left:
        st.html(f"""
            <div class="exec-panel">
                <div class="exec-claim"><h3>CFO · Current economics</h3>
                <span class="exec-label supported">Supported</span></div>
                <div class="exec-kpi" style="color:{RED}">{money(margin_per_order)} / order</div>
                <p>Night orders generate <b>{money(e["variable"])}</b> of contribution before
                <b>{money(e["fixed"])}</b> in fixed store-night costs. The operating model
                destroys contribution overall, even though variable contribution is positive.</p>
            </div>
        """)
    with right:
        st.html(f"""
            <div class="exec-panel">
                <div class="exec-claim"><h3>Growth · Demand and habit</h3>
                <span class="exec-label partial">Partially supported</span></div>
                <div class="exec-kpi" style="color:{TEAL}">{e["lift"]:+.2f}% frequency</div>
                <p>The randomised waiver raised repeat behaviour across all assigned users
                by <b>{e["repeat_effect_pp"]:+.2f} pp</b>, but reduced variable contribution by <b>{money(abs(e["variable_effect"]))} per user</b>.
                Weekly lift fell from {e["first_lift"]:+.2f}% to {e["last_lift"]:+.2f}%.
                A durable habit after removing the fee waiver remains unproven.</p>
            </div>
        """)

    recommendations = {
        "Bengaluru": "Retain; test path to break-even",
        "Mumbai": "Retain conditionally; optimise",
        "Gurugram": "Review hours and store footprint",
        "Hyderabad": "Prioritise store-level restructuring",
    }
    cities["recommendation"] = cities.city.map(recommendations).fillna("Review store-night economics")
    plan = pd.DataFrame([
        {"Week": 1, "Action": "Audit avoidable costs and design a randomised fee test.",
         "Owner": "Finance + Growth", "Success metric": "Variable contribution per assigned user"},
        {"Week": 2, "Action": "Pilot shorter windows or selected store consolidation.",
         "Owner": "Operations", "Success metric": "Avoidable cost and retained demand"},
        {"Week": 3, "Action": "Test targeted incentives or basket thresholds.",
         "Owner": "Growth", "Success metric": "Incremental variable contribution"},
        {"Week": 4, "Action": "Review the pilot; continue follow-up for retention.",
         "Owner": "Leadership", "Success metric": "Contribution, service and retention"},
    ])

    left, right = st.columns(2)
    with left:
        # A compact bar comparison with signed values and adjacent actions.
        # Magnitudes use the same scale; bar lengths are not projected savings.
        scale = max(float(cities.margin_per_order.abs().max()), 1)
        rows = []
        for r in cities.sort_values("margin_per_order", ascending=False).itertuples():
            width = min(100, abs(r.margin_per_order) / scale * 100)
            tone = RED if r.margin_per_order < 0 else TEAL
            rows.append(f"""
              <div class="exec-row">
                <span class="exec-city">{escape(r.city)}</span>
                <div>
                  <div class="exec-mval" style="color:{tone}">{money(r.margin_per_order)}</div>
                  <div class="exec-meter" title="Magnitude of margin per order">
                    <span style="width:{width:.3f}%;background:{tone}"></span>
                  </div>
                </div>
                <span class="exec-action">{escape(r.recommendation)}</span>
              </div>
            """)
        st.html(f"""
          <div class="exec-panel">
            <h3>City priorities</h3>
            <div class="exec-note">Observed contribution / night order · proposed actions</div>
            {''.join(rows)}
            <p class="exec-note">Longer red bars indicate larger losses per order.</p>
          </div>
        """)
    with right:
        rows = []
        for r in plan.to_dict("records"):
            rows.append(f"""
              <div class="exec-plan">
                <span class="exec-week">W{r["Week"]}</span>
                <div><strong>{escape(r["Owner"])} · {escape(r["Action"])}</strong>
                  <small>Measure: {escape(r["Success metric"])}.</small></div>
              </div>
            """)
        st.html(f"""
          <div class="exec-panel">
            <h3>Four-week pilot</h3>
            <div class="exec-note">Test changes; do not count estimated savings as realised.</div>
            {''.join(rows)}
          </div>
        """)

    st.html(f"""
      <div class="exec-gate">
        <b>Decision gate</b> · Expand only where observed contribution is sustainably
        non-negative after operating costs, including store-night costs, with acceptable service, refund and retention outcomes.
        The baseline 28-day forecast (23 Nov – 20 Dec 2026) projected
        <b>{money(e["forecast_margin"])}</b> under the existing cost model; it is not an observed result.
      </div>
    """)
    with st.expander("Risks, supporting evidence and decision guardrails"):
        st.markdown("""
- Closure or hour reductions may shift demand to other stores or daytime; avoidable costs must be verified.
- The eight-week experiment measures the fee waiver, not the causal effect of shutting Night Owl down.
- Conversion, AOV and daytime spillover were not statistically significant; non-significance is not proof of no effect.
- Retention after subsidy withdrawal was not observed. Measure it in follow-up.
- Forecasts and proposed operational changes are conditional, not guaranteed savings.
        """)
        st.dataframe(cities.round(2), hide_index=True, use_container_width=True)

    st.download_button("Download action plan", plan.to_csv(index=False),
                       file_name="zippto_management_action_plan.csv", mime="text/csv")
    next_page("Explore Ask Zippto →", "Ask Zippto")
