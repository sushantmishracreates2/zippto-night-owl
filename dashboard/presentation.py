"""Presentation-only helpers used by the redesigned views."""
from html import escape
import math
import streamlit as st
from dashboard.components import format_currency, format_percentage

TEAL="#087F76"; RED="#C64F55"; BLUE="#49698B"; AMBER="#C18C39"; NAVY="#14253B"

def number(v):
    return f"{int(v):,}"

def money(v):
    return "N/A" if v is None or not math.isfinite(float(v)) else format_currency(float(v))

def percent(v):
    return "N/A" if v is None or not math.isfinite(float(v)) else format_percentage(float(v))

def sign_colour(v):
    return RED if v is not None and v < 0 else TEAL if v is not None and v > 0 else NAVY

def kpi(label, value, note="", colour=NAVY):
    st.html(f'<div class="zip-kpi"><div class="zip-kpi-label">{escape(str(label))}</div>'
            f'<div class="zip-kpi-value" style="color:{colour}">{escape(str(value))}</div>'
            f'<div class="zip-kpi-note">{escape(str(note))}</div></div>')

def kpi_row(items):
    for col, item in zip(st.columns(len(items)), items):
        with col:
            kpi(*item)

def health_kpis(k):
    kpi_row([
        ("Orders",number(k["orders"]),"Delivered"),
        ("Gross GMV", money(k["gross_gmv"]),"Before refunds"),
        ("AOV",money(k["aov"]),"Gross GMV / order"),
        ("Margin / order",money(k["margin_per_order"]),"Allocated costs",sign_colour(k["margin_per_order"])),
        ("Repeat rate",percent(k["repeat_rate"]),"≥2 orders in scope",TEAL),
        ("On-time",percent(k["on_time_pct"]),"Within promise",TEAL),
    ])

def insight(title, body, tone="teal"):
    css="" if tone=="teal" else tone
    st.html(f'<div class="zip-insight {css}"><strong>{escape(str(title))}</strong>'
            f'<span>{escape(str(body))}</span></div>')

def chart(fig, key, height=300, **layout):
    defaults=dict(template="plotly_white",height=height,margin=dict(l=14,r=14,t=28,b=12),
                  font=dict(family="Arial",color="#18283D",size=12),paper_bgcolor="white",
                  plot_bgcolor="white",legend=dict(orientation="h"))
    defaults.update(layout)
    fig.update_layout(**defaults)
    st.plotly_chart(fig, key=key, use_container_width=True, theme=None, config={"displaylogo":False})

def next_page(label, name):
    st.button(label,type="primary",key=f"next_{name}",
              on_click=lambda:st.session_state.update(navigation=name))


def compact_dataframe(data, **kwargs):
    """Keep exact audit values available without using an entire viewport."""
    kwargs.setdefault("hide_index", True)
    kwargs.setdefault("use_container_width", True)
    kwargs.setdefault("height", min(300, max(78, 36 * (len(data) + 1) + 4)))
    st.dataframe(data, **kwargs)
