import streamlit as st


NAVY = "#0F172A"
SLATE = "#1E293B"
TEAL = "#0D9488"
RED = "#DC2626"
AMBER = "#D97706"
BACKGROUND = "#F8FAFC"


def apply_theme():

    st.html("""
<style>

.stApp {
    background-color: #F8FAFC;
}

/* Main workspace */

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

h1 {
    font-weight: 750 !important;
    letter-spacing: -1.2px;
}

h2, h3 {
    letter-spacing: -0.4px;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background-color: #0F172A;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #E2E8F0 !important;
}

[data-testid="stSidebar"] [role="radio"] {
    color: #E2E8F0;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 5px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 7px 8px;
    border-radius: 6px;
    transition: background-color 0.15s ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background-color: #1E293B;
}

/* KPI cards */

[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px;
    box-shadow: 0 2px 5px rgba(15,23,42,0.04);
}

[data-testid="stMetricValue"] {
    font-size: 1.8rem;
    font-weight: 750;
}

[data-testid="stMetricLabel"] {
    font-size: 0.85rem;
}

/* Buttons */

div.stButton > button[kind="primary"] {
    background-color: #0D9488;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    padding: 0.7rem 1.5rem;
}

/* Introduction hero */

.hero {
    background: radial-gradient(
        ellipse at top right,
        #234354 0%,
        #1E293B 35%,
        #0F172A 80%
    );

    padding: 42px 25px;
    border-radius: 18px;
    text-align: center;
    color: white;
}

.hero h1 {
    color: #FFFFFF !important;
    font-size: clamp(2rem, 4vw, 3rem);
    margin: 12px 0;
}

.hero p {
    color: #CBD5E1;
    font-size: 1rem;
}

.eyebrow {
    color: #5EEAD4;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 3px;
}

/* CFO and Growth cards */

.perspective-card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 22px;
    min-height: 190px;
}

.cfo-card {
    border-top: 4px solid #DC2626;
}

.growth-card {
    border-top: 4px solid #0D9488;
}

.perspective-label {
    color: #64748B;
    font-size: 0.7rem;
    letter-spacing: 1.5px;
    font-weight: 700;
}

.perspective-card h2 {
    color: #0F172A;
    font-size: 1.5rem;
    margin: 10px 0;
}

.perspective-card h3 {
    font-size: 1.1rem;
}

.cfo-card h3 {
    color: #DC2626;
}

.growth-card h3 {
    color: #0D9488;
}

.perspective-card p {
    color: #64748B;
    font-size: 0.95rem;
    line-height: 1.6;
}

/* Insight sections */

.insight-box {
    background-color: #F0FDFA;
    border-left: 4px solid #0D9488;
    padding: 20px;
    border-radius: 8px;
    margin: 15px 0;
}

.warning-box {
    background-color: #FEF2F2;
    border-left: 4px solid #DC2626;
    padding: 20px;
    border-radius: 8px;
    margin: 15px 0;
}

</style>
""")