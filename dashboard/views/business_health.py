from dataclasses import replace
import streamlit as st
import plotly.express as px

from dashboard.filters import render_filters
from dashboard.kpi_engine import calculate_kpis, filter_orders, aggregate_metrics, DashboardFilters
from dashboard.presentation import health_kpis,kpi_row,money,percent,number,chart,insight,TEAL,BLUE,RED,sign_colour,compact_dataframe

def render(data):
    st.title("Business health")
    st.caption("Explore performance from network level down to store and hour. All primary metrics follow your filters.")
    filters=render_filters(data["stores"])
    df=filter_orders(data["orders"],filters)
    k=calculate_kpis(data["orders"],data["repeat"],filters)
    health_kpis(k)
    if not k["orders"]:
        st.info("No delivered orders match the selected filters.")
        return
    left,right=st.columns(2)
    with left,st.container(border=True):
        st.subheader("Demand across the launch")
        weekly=aggregate_metrics(df,"week_number").sort_values("week_number")
        weekly["launch_week"]=weekly.week_number-8
        fig=px.line(weekly,x="launch_week",y="orders",markers=True,color_discrete_sequence=[TEAL])
        chart(fig,"health_week",260,xaxis_title="Launch week",yaxis_title="Delivered orders")
    with right,st.container(border=True):
        st.subheader("Demand by hour")
        hourly=aggregate_metrics(df,"order_hour").sort_values("order_hour")
        hourly["Hour"]=hourly.order_hour.map(lambda h:f"{h:02d}:00")
        fig=px.bar(hourly,x="Hour",y="orders",text_auto=",",color_discrete_sequence=[BLUE])
        fig.update_traces(textposition="outside",cliponaxis=False)
        chart(fig,"health_hour",260,xaxis_title="Order hour · IST",yaxis_title="Delivered orders")
    left,right=st.columns([1.45,1])
    with left,st.container(border=True):
        st.subheader("Day vs night benchmark")
        st.caption("All post-launch delivered orders — independent of the current filters.")
        bands={band:calculate_kpis(data["orders"],data["repeat"],DashboardFilters(hour_band=band))
               for band in ["Day","Night"]}
        day,night=bands["Day"],bands["Night"]
        insight("Economics", f'Day {money(day["margin_per_order"])} → Night {money(night["margin_per_order"])} contribution per order.',
                "red" if night["margin_per_order"] < day["margin_per_order"] else "teal")
        insight("Delivery performance", f'Day {percent(day["on_time_pct"])} → Night {percent(night["on_time_pct"])} on time.')
        with st.expander("Full day/night comparison"):
            context=[{"Band":band,"Orders":number(r["orders"]),"Gross GMV":money(r["gross_gmv"]),
                      "AOV":money(r["aov"]),"CM/order":money(r["margin_per_order"]),
                      "Repeat":percent(r["repeat_rate"]),"On-time":percent(r["on_time_pct"])}
                     for band,r in bands.items()]
            compact_dataframe(context)
    with right,st.container(border=True):
        st.subheader("Operational signal")
        insight("Selected contribution",f'{money(k["total_margin"])} across {number(k["orders"])} delivered orders.',
                "red" if k["total_margin"]<0 else "teal")
        insight("Service and refunds",f'{percent(k["on_time_pct"])} delivered on time; {percent(k["refund_rate"])} of gross GMV refunded.')
        st.caption("Margin includes allocated shared store costs; filtered allocations are not avoidable savings.")
    with st.expander("More metrics and daily contribution"):
        kpi_row([("Net GMV",money(k["net_gmv"]),"After refunds"),
                 ("Total contribution",money(k["total_margin"]),"After allocated costs",sign_colour(k["total_margin"])),
                 ("Refunded GMV",percent(k["refund_rate"]),"Refunds / gross GMV")])
        daily=aggregate_metrics(df,"order_date").sort_values("order_date")
        fig=px.line(daily,x="order_date",y="total_margin",markers=True,color_discrete_sequence=[TEAL])
        fig.add_hline(y=0,line_dash="dot",line_color=RED)
        chart(fig,"health_daily_margin",260,yaxis_title="Contribution (₹)",xaxis_title=None)
    with st.container(border=True):
        st.subheader("Performance drill-down")
        drill=st.radio("Break down by",["City","Store","Week","Hour"],horizontal=True,key="health_drill")
        group={"City":"city","Store":"store_id","Week":"week_number","Hour":"order_hour"}[drill]
        breakdown=aggregate_metrics(df,group)
        if drill in ("Week","Hour"):
            breakdown=breakdown.sort_values(group)
            breakdown["Category"]=breakdown[group].map(lambda x:f"W{int(x)-8}" if drill=="Week" else f"{int(x):02d}:00")
        else:
            breakdown=breakdown.sort_values("total_margin")
            breakdown["Category"]=breakdown[group]
        breakdown["Status"]=breakdown.total_margin.map(lambda x:"Loss-making" if x<0 else "Positive")
        fig=px.bar(breakdown,x="Category",y="total_margin",color="Status",
                   color_discrete_map={"Loss-making":RED,"Positive":TEAL},
                   hover_data=["orders","margin_per_order"])
        chart(fig,"health_drill_chart",300,xaxis_title=drill,yaxis_title="Contribution (₹)")
        with st.expander("Drill-down data and download"):
            compact_dataframe(breakdown.round(2),hide_index=True,use_container_width=True)
            st.download_button("Download drill-down",breakdown.to_csv(index=False),file_name="zippto_health_drilldown.csv",mime="text/csv")
