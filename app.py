import streamlit as st


st.set_page_config(
    page_title="Zippto | Night Owl Intelligence",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)


from dashboard.theme import apply_theme

from dashboard.data_loader import load_dashboard_data

from dashboard.views import (
    introduction,
    data_overview,
    business_health,
    geographic_intelligence,
    financial_diagnosis,
    growth_experiment,
    strategy_forecasting,
    final_verdict,
    ask_zippto
)


apply_theme()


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


PAGE_RENDERERS = {

    "Data Overview":
        data_overview.render,

    "Business Health":
        business_health.render,

    "Geographic Intelligence":
        geographic_intelligence.render,

    "Financial Diagnosis":
        financial_diagnosis.render,

    "Growth & Experiment":
        growth_experiment.render,

    "Strategy & Forecasting Lab":
        strategy_forecasting.render,

    "Final Verdict":
        final_verdict.render,

    "Ask Zippto":
        ask_zippto.render

}


if "navigation" not in st.session_state:

    st.session_state["navigation"] = "Introduction"


with st.sidebar:

    _ = st.html("""
        <div style="padding:10px 0 15px 0;">
            <div style="
                color:#5EEAD4;
                font-size:36px;
                font-weight:800;
                letter-spacing:-2px;
            ">
                zippto.
            </div>

            <div style="
                color:#94A3B8;
                font-size:11px;
                letter-spacing:2px;
                font-weight:600;
            ">
                NIGHT OWL INTELLIGENCE
            </div>
        </div>
    """)

    st.divider()

    page = st.radio(
        "Investigation",
        PAGES,
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("**Business Review**")

    st.caption("August – November 2026")

    st.caption("4 cities | 16 observation weeks")

    st.caption("8 post-launch weeks")

    st.divider()

    _ = st.html("""
        <div style="
            color:#94A3B8;
            font-size:11px;
            padding:8px 0;
        ">
            ZIP PTO NIGHT OWL PROJECT<br>
            Decision Support Dashboard
        </div>
    """)


if page == "Introduction":

    introduction.render()

else:

    data = load_dashboard_data()

    PAGE_RENDERERS[page](data)