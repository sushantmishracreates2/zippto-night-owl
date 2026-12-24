import streamlit as st


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Zippto | Night Owl Intelligence",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# DASHBOARD IMPORTS
# =========================================================

from dashboard.theme import apply_theme
from dashboard.data_loader import load_dashboard_data

from dashboard.views import (
    introduction,
    data_overview,
    business_health,
    geographic_intelligence, financial_diagnosis,
    growth_experiment
)


# =========================================================
# APPLICATION THEME
# =========================================================

apply_theme()


# =========================================================
# NAVIGATION CONFIGURATION
# =========================================================

PAGES = [
    "Introduction",
    "Data Overview",
    "Business Health",
    "Geographic Intelligence",
    "Financial Diagnosis",
    "Growth & Experiment",
    "Strategy & Forecasting Lab",
    "Final Verdict",
    "Ask Zippto"
]


if "navigation" not in st.session_state:
    st.session_state["navigation"] = "Introduction"


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    # Brand identity

    _ = st.html("""
<div style="padding: 10px 0 15px 0;">

    <div style="
        color: #5EEAD4;
        font-size: 38px;
        font-weight: 800;
        letter-spacing: -2px;
        line-height: 1.1;
    ">
        zippto.
    </div>

    <div style="
        color: #94A3B8;
        font-size: 10px;
        font-weight: 600;
        letter-spacing: 2px;
        margin-top: 8px;
    ">
        NIGHT OWL INTELLIGENCE
    </div>

</div>
""")

    st.divider()

    # Navigation menu

    page = st.radio(
        "Investigation",
        PAGES,
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    # Project information

    st.markdown("**Business Review**")

    st.caption("August – November 2026")

    st.caption("4 cities | 16 observation weeks")

    st.caption("8 post-launch weeks")

    st.divider()

    _ = st.html("""
<div style="
    font-size: 11px;
    color: #94A3B8;
    line-height: 1.7;
">
    ZIP PTO NIGHT OWL PROJECT<br>
    Business Intelligence & Decision Support<br><br>
    Built with Python, DuckDB, Streamlit and Plotly.
</div>
""")


# =========================================================
# PAGE ROUTING
# =========================================================

# PAGE 1 — INTRODUCTION

if page == "Introduction":

    introduction.render()


# PAGE 2 — DATA OVERVIEW

elif page == "Data Overview":

    data = load_dashboard_data()

    data_overview.render(data)


# PAGE 3 — BUSINESS HEALTH

elif page == "Business Health":

    data = load_dashboard_data()

    business_health.render(data)


# PAGE 4 — GEOGRAPHIC INTELLIGENCE

elif page == "Geographic Intelligence":

    data = load_dashboard_data()

    geographic_intelligence.render(data)


# PAGE 5 — FINANCIAL DIAGNOSIS

elif page == "Financial Diagnosis":

    data = load_dashboard_data()

    financial_diagnosis.render(data)

# PAGE 6 — GROWTH & EXPERIMENT

elif page == "Growth & Experiment":

    data = load_dashboard_data()

    growth_experiment.render(data)


# PAGE 7 — STRATEGY & FORECASTING LAB

elif page == "Strategy & Forecasting Lab":

    st.title("Strategy & Forecasting Lab")

    st.caption(
        "Simulating alternative business strategies "
        "and forecasting future operational performance."
    )

    st.info(
        "Demand forecasting, profitability simulations "
        "and strategic scenario comparisons will be "
        "available here."
    )


# PAGE 8 — FINAL VERDICT

elif page == "Final Verdict":

    st.title("Final Verdict")

    st.caption(
        "Translating analytical evidence into "
        "actionable management decisions."
    )

    st.info(
        "The CFO versus Growth assessment, strategic "
        "recommendations and executive decision brief "
        "will be available here."
    )


# PAGE 9 — ASK ZIP PTO

elif page == "Ask Zippto":

    st.title("Ask Zippto")

    st.caption(
        "Explore business performance through "
        "natural-language analytical questions."
    )

    st.info(
        "The interactive analytical assistant "
        "will be available here."
    )