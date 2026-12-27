import streamlit as st
import plotly.express as px
from dashboard.data_loader import load_report
from dashboard.kpi_engine import aggregate_metrics
from dashboard.presentation import kpi_row, money, number, chart, TEAL, RED, BLUE

def navigate_to_data():
    st.session_state["navigation"]="Data Overview"

def render(data=None):
    if data is None:
        from dashboard.data_loader import load_dashboard_data
        data=load_dashboard_data()
    d=data["orders"]
    post=d[d.is_post_launch]
    b=aggregate_metrics(post,"hour_band")
    night=b.loc[b.hour_band.eq("Night")].iloc[0]
    weekly=load_report("experiment/weekly_lift.csv")
    groups=load_report("experiment/group_metrics.csv").set_index("experiment_group")
    lift=(groups.loc["free_delivery","orders_per_assigned_user"]/groups.loc["control","orders_per_assigned_user"]-1)*100
    st.html("""<div class="hero"><div class="eyebrow">NIGHT OWL · EXECUTIVE INTELLIGENCE</div>
    <h1>Late-night demand.<br>Daylight on the economics.</h1>
    <p>Zippto's midnight delivery pilot created demand — but does growth justify the cost?
    Explore the evidence behind a decision to restructure, rather than expand unchanged.</p></div>""")
    _, centre, _=st.columns([2,1,2])
    centre.button("Let's Go →",type="primary",use_container_width=True,on_click=navigate_to_data,key="welcome_start")
    kpi_row([
      ("Cleaned delivered orders",number(data["overview"]["tables"]["fact_orders"]["rows"]),"16-week dataset"),
      ("Night orders since launch",number(night.orders),f"{100*night.orders/b.orders.sum():.2f}% of post-launch orders"),
      ("Night contribution",money(night.total_margin),f"{money(night.margin_per_order)} per order",RED),
      ("Free delivery frequency lift",f"+{lift:.2f}%","ITT · all assigned users",TEAL),
    ])
    left,right=st.columns(2)
    with left,st.container(border=True):
        st.subheader("CFO: night operates at a loss")
        st.caption("Contribution per order, after launch")
        fig=px.bar(b,x="hour_band",y="margin_per_order",color="hour_band",text=b["margin_per_order"].map(money),
                   color_discrete_map={"Day":TEAL,"Night":RED})
        fig.update_traces(textposition="outside",cliponaxis=False)
        chart(fig,"welcome_margin",260,showlegend=False,xaxis_title=None,yaxis_title="₹ per order")
    with right,st.container(border=True):
        st.subheader("Growth: the lift fades")
        st.caption("Weekly treatment lift in orders per assigned user")
        fig=px.line(weekly,x="experiment_week",y="lift_pct",markers=True,color_discrete_sequence=[TEAL])
        fig.add_hline(y=0,line_dash="dot",line_color=BLUE)
        chart(fig,"welcome_lift",260,xaxis_title="Launch week",yaxis_title="Lift (%)")
