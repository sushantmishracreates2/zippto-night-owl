"""Interactive India map; coordinates refer to city centres, not stores."""
from html import escape
import math
import pandas as pd
from dashboard.kpi_engine import aggregate_metrics

COORDINATES={"Bengaluru":(12.9716,77.5946),"Mumbai":(19.0760,72.8777),
             "Hyderabad":(17.3850,78.4867),"Gurugram":(28.4595,77.0266)}

def map_store_data(filtered_orders, directory, filters):
    """Use the *already-filtered* order aggregate, including allocated store costs."""
    metrics=aggregate_metrics(filtered_orders,["city","store_id"])
    fields=["city","store_id","orders","total_margin","net_gmv","margin_per_order","on_time_pct"]
    stores=directory[["city","store_id","night_enabled"]].merge(metrics[fields],how="left",on=["city","store_id"],validate="one_to_one")
    stores["in_scope"]=True
    if filters.city!="All":
        stores=stores.loc[stores.city.eq(filters.city)].copy()
    if filters.store_id!="All":
        stores.loc[~stores.store_id.eq(filters.store_id),"in_scope"]=False
    if filters.hour_band=="Night":
        stores.loc[~stores.night_enabled,"in_scope"]=False
    stores[["orders","total_margin","net_gmv"]]=stores[["orders","total_margin","net_gmv"]].fillna(0)
    stores["orders"]=stores.orders.astype(int)
    return stores

def render_city_map(cities, filtered_orders, directory, filters):
    import streamlit as st
    import plotly.graph_objects as go
    from dashboard.presentation import money,number,percent,kpi,RED,TEAL,BLUE

    stores=map_store_data(filtered_orders,directory,filters)
    all_cities=cities.city.tolist()
    max_orders=max(1,cities.orders.max())
    def hover(row):
        available=stores[stores.city.eq(row.city)].sort_values("store_id")
        rows=[]
        for s in available.itertuples():
            suffix=(f"{number(s.orders)} orders · {money(s.margin_per_order)}/order" if s.in_scope
                    else "Outside selected scope")
            badge=" · day only" if not s.night_enabled else ""
            rows.append(f"{escape(s.store_id)}{badge}: {suffix}")
        return (f"<b>{escape(row.city)}</b><br>{number(row.orders)} orders · {money(row.total_margin)} contribution"
                f"<br>Margin/order: {money(row.margin_per_order)}<br>On-time: {percent(row.on_time_pct)}"
                f"<br><b>{len(available)} stores · {int(available.night_enabled.sum())} night-enabled</b><br>"
                +"<br>".join(rows))
    fig=go.Figure(go.Scattermap(
        lat=[COORDINATES[c][0] for c in all_cities],
        lon=[COORDINATES[c][1] for c in all_cities],
        mode="markers+text", text=all_cities,textposition="top right",
        textfont=dict(size=13,color="#14253B"),customdata=[[c] for c in all_cities],
        hovertext=[hover(row) for row in cities.itertuples()],
        hovertemplate="%{hovertext}<extra></extra>",
        marker=dict(size=[max(15,38*math.sqrt(v/max_orders)) for v in cities.orders],
                    color=[RED if v<0 else TEAL for v in cities.total_margin],opacity=.86),
        name="Cities"
    ))
    fig.update_layout(map=dict(style="carto-positron",center=dict(lat=21,lon=79),zoom=3.5),
                      margin=dict(l=0,r=0,t=0,b=0),height=500,paper_bgcolor="white",
                      hoverlabel=dict(bgcolor="white",font_size=12,font_color="#14253B"),showlegend=False,
                      clickmode="event+select")
    left,right=st.columns([1.45,1])
    with left,st.container(border=True):
        st.subheader("Zippto delivery · India")
        st.caption("Hover on a pin for city economics and store IDs. Select a city for the detail panel.")
        event=st.plotly_chart(fig,key="city_india_map",use_container_width=True,theme=None,
                              on_select="rerun",selection_mode="points",
                              config={"displaylogo":False,"scrollZoom":True})
        st.caption("Pin area = order volume. Red = negative contribution; teal = non-negative. City centres are approximate; the source has no store coordinates. Internet required for map tiles.")
    candidate=None
    points=event.selection.points if event is not None else []
    if points:
        custom=points[-1].get("customdata")
        if custom is not None and len(custom) and custom[0] in all_cities:
            candidate=custom[0]
        else:
            index=points[-1].get("point_index",points[-1].get("pointIndex"))
            if isinstance(index,int) and 0<=index<len(all_cities):
                candidate=all_cities[index]
    # New map selections drive the dropdown once. Manual choices are not
    # overwritten by a selection event retained across Streamlit reruns.
    if st.session_state.get("city_inspector") not in all_cities:
        st.session_state["city_inspector"]=all_cities[0]
    if candidate in all_cities and candidate!=st.session_state.get("map_last_city_selection"):
        st.session_state["city_inspector"]=candidate
    st.session_state["map_last_city_selection"]=candidate
    with right,st.container(border=True):
        st.subheader("Store intelligence")
        # Dropdown remains available even when MapLibre point selection is not supported.
        selected=st.selectbox("Inspect city",all_cities,key="city_inspector")
        c=cities.loc[cities.city.eq(selected)].iloc[0]
        a,b=st.columns(2)
        with a:kpi("Orders",number(c.orders),"Selected scope")
        with b:kpi("Margin / order",money(c.margin_per_order),"Allocated costs",RED if c.total_margin<0 else TEAL)
        a,b=st.columns(2)
        with a:kpi("Contribution",money(c.total_margin),"Selected scope",RED if c.total_margin<0 else TEAL)
        with b:kpi("Night-enabled",f'{int(stores.loc[stores.city.eq(selected),"night_enabled"].sum())} / {int(stores.city.eq(selected).sum())}',"Store directory")
        detail=stores.loc[stores.city.eq(selected)].sort_values(["night_enabled","store_id"],ascending=[False,True])
        max_store=max(1,detail.orders.max())
        for r in detail.itertuples():
            col=RED if r.total_margin<0 else TEAL
            note=f"{number(r.orders)} orders" if r.in_scope else "Outside selected scope"
            val=money(r.total_margin) if r.in_scope else "—"
            badge="Night-enabled" if r.night_enabled else "Day only"
            st.html(f'<div class="zip-store"><div class="zip-store-head"><b>{escape(r.store_id)}</b>'
                    f'<span class="zip-badge{" grey" if not r.night_enabled else ""}">{badge}</span></div>'
                    f'<div class="zip-store-meta"><span>{note}</span><b style="color:{col}">{val}</b></div>'
                    f'<div class="zip-track"><div class="zip-fill" style="width:{100*r.orders/max_store:.2f}%;background:{col}"></div></div></div>')
        st.caption("Shared store costs are allocated to orders under the selected filters. For full night-store economics, use the ledger tab.")
