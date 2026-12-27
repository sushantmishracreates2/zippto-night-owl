import streamlit as st

st.set_page_config(page_title="Zippto | Night Owl Intelligence", page_icon="🌙",
                   layout="wide", initial_sidebar_state="expanded")

from dashboard.theme import apply_theme
from dashboard.data_loader import load_dashboard_data
from dashboard.views import (introduction, data_overview, business_health,
    geographic_intelligence, financial_diagnosis, growth_experiment,
    strategy_forecasting, final_verdict, ask_zippto)

apply_theme()

PAGES = {
    "Introduction": ("Welcome", introduction.render),
    "Data Overview": ("Data Overview", data_overview.render),
    "Business Health": ("Business Health", business_health.render),
    "Geographic Intelligence": ("City Intelligence", geographic_intelligence.render),
    "Financial Diagnosis": ("Unit Economics", financial_diagnosis.render),
    "Growth & Experiment": ("Growth & Experiment", growth_experiment.render),
    "Strategy & Forecasting Lab": ("Strategy & Forecast", strategy_forecasting.render),
    "Final Verdict": ("Executive Decision", final_verdict.render),
    "Ask Zippto": ("Ask Zippto", ask_zippto.render),
}
if st.session_state.get("navigation") not in PAGES:
    st.session_state["navigation"] = "Introduction"

def navigate_to(page_name):
    st.session_state["navigation"] = page_name

# Keep the original route IDs so existing navigation callbacks still work.
NAV_GROUPS = [
    ("OVERVIEW", [
        ("Introduction", "home"),
        ("Data Overview", "database"),
        ("Business Health", "monitoring"),
    ]),
    ("INVESTIGATION", [
        ("Geographic Intelligence", "location_on"),
        ("Financial Diagnosis", "account_balance_wallet"),
        ("Growth & Experiment", "science"),
    ]),
    ("DECISION & ACTION", [
        ("Strategy & Forecasting Lab", "query_stats"),
        ("Final Verdict", "assignment_turned_in"),
        ("Ask Zippto", "chat"),
    ]),
]

with st.sidebar:
    st.html("""
      <div class="zip-brand"><span class="zip-logo">z.</span><div>
      <strong>zippto</strong><small>NIGHT OWL INTELLIGENCE</small></div></div>
    """)
    with st.container(key="zip_navigation"):
        for group, routes in NAV_GROUPS:
            st.html(f'<div class="zip-nav-label">{group}</div>')
            for name, icon in routes:
                label, _ = PAGES[name]
                st.button(label, icon=f":material/{icon}:", key=f"nav_{name}",
                          use_container_width=True,
                          type="primary" if st.session_state["navigation"] == name else "secondary",
                          on_click=navigate_to, args=(name,))
    st.html("""<div class="zip-sidebar-status"><b>● Dataset validated</b>
      <div>4 cities · 16 observation weeks</div>
      <div>8 post-launch weeks</div>
      <div>Night: 00:00–04:00 IST</div></div>""")

page = st.session_state["navigation"]
label, renderer = PAGES[page]
st.html(f'<div class="zip-topbar"><span>Night Owl / <b>{label}</b></span>'
        '<span class="zip-verified">● Validated dataset &nbsp; | &nbsp; IST · INR</span></div>')
try:
    data = load_dashboard_data()
except (FileNotFoundError, ValueError) as exc:
    st.error(f"Dashboard data is unavailable: {exc}")
    st.stop()
renderer(data)

st.html('<div class="zip-footer">Zippto Night Owl · Verified analytical exports · Observed period: 03 Aug – 22 Nov 2026</div>')
