import streamlit as st
from html import escape


def format_currency(value):

    if value is None:
        return "N/A"

    sign = "−" if value < 0 else ""
    amount = abs(value)

    if amount >= 1e7:
        return f"{sign}₹{amount / 1e7:,.2f} Cr"

    if amount >= 1e5:
        return f"{sign}₹{amount / 1e5:,.2f} L"

    return f"{sign}₹{amount:,.2f}"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def financial_metric(label, value, description=""):

    if value is None:
        colour = "#64748B"

    elif value < 0:
        colour = "#DC2626"

    elif value > 0:
        colour = "#0D9488"

    else:
        colour = "#64748B"

    st.html(f"""
<div style="
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px;
    min-height: 105px;
    box-shadow: 0 2px 5px rgba(15,23,42,0.04);
">

    <div style="
        font-size: 14px;
        color: #334155;
        margin-bottom: 8px;
    ">
        {escape(label)}
    </div>

    <div style="
        color: {colour};
        font-size: 29px;
        font-weight: 750;
    ">
        {escape(format_currency(value))}
    </div>

    <div style="
        font-size: 11px;
        color: #64748B;
        margin-top: 5px;
    ">
        {escape(description)}
    </div>

</div>
""")