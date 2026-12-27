from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from dashboard.data_loader import load_report, DATA_DIR
from dashboard.presentation import number,kpi_row,chart,insight,next_page,TEAL,BLUE,compact_dataframe

def render(data):
    overview=data["overview"]; tables=overview["tables"]; cleaning=overview["cleaning_summary"]
    raw=int(cleaning["raw_order_rows"]); dup=int(cleaning["total_duplicates_removed"])
    tests=int(cleaning["test_rows_removed"]); delivered=int(cleaning["clean_delivered_orders"])
    refunds=int(cleaning["clean_refund_rows"]); canceled=int(cleaning["clean_cancelled_rows"])
    st.title("Data quality & coverage")
    st.caption("Understand the dataset before interpreting business performance · 03 Aug – 22 Nov 2026")
    kpi_row([("Raw order rows",number(raw),"All 16 weeks"),("Delivered orders",number(delivered),"Unique cleaned order IDs",TEAL),
             ("Assigned customers",number(tables["dim_customers"]["rows"]),"Randomised experiment"),
             ("Stores / riders",f'{tables["dim_stores"]["rows"]} / {tables["dim_riders"]["rows"]}',f'{int(data["stores"].night_enabled.sum())} night-enabled stores')])
    with st.container(border=True):
        st.subheader("Cleaning pipeline")
        st.html(f"""<div class="zip-flow">
          <div class="zip-flow-cell"><small>Raw rows</small><strong>{raw:,}</strong><small>As received</small></div><span class="zip-flow-arrow">→</span>
          <div class="zip-flow-cell"><small>Deduplicated</small><strong>{raw-dup:,}</strong><small>Removed {dup:,} duplicate rows</small></div><span class="zip-flow-arrow">→</span>
          <div class="zip-flow-cell"><small>Non-test records</small><strong>{raw-dup-tests:,}</strong><small>Removed {tests:,} test rows</small></div><span class="zip-flow-arrow">→</span>
          <div class="zip-flow-cell" style="background:#E5F3F0"><small>Delivered orders</small><strong style="color:#087F76">{delivered:,}</strong><small>Refunds linked, cancellations isolated</small></div></div>""")
        st.caption(f"Separate records: {refunds:,} refunds and {canceled:,} cancellations. City and timezone corrections do not remove orders.")
    audit=load_report("data_quality_audit.csv")
    left,right=st.columns([1.5,1])
    with left,st.container(border=True):
        st.subheader("Data quality audit")
        city_rows = audit.loc[audit.issue.eq("Non-standard city names"), "before"].iloc[0]
        utc_rows = audit.loc[audit.issue.eq("UTC timestamps"), "before"].iloc[0]
        insight("City names reconciled", f"{number(city_rows)} records standardised to four canonical cities.")
        insight("Local time restored", f"{number(utc_rows)} UTC records after exact deduplication were converted to IST.")
        st.caption("All recorded quality issues are resolved in the delivered-order fact table; refunds and cancellations remain separate.")
        with st.expander("Full before/after cleaning audit"):
            st.caption("Counts refer to each cleaning stage and must not be added together.")
            compact_dataframe(audit)
            st.download_button("Download cleaning audit",audit.to_csv(index=False),file_name="zippto_data_quality_audit.csv",mime="text/csv")
    with right,st.container(border=True):
        st.subheader("Before launch vs after launch")
        periods=data["orders"].groupby("is_post_launch",as_index=False).orders.sum()
        periods["Period"]=periods.is_post_launch.map({False:"Before launch",True:"Since launch"})
        fig=px.bar(periods,x="Period",y="orders",color="Period",text_auto=",",
                   color_discrete_map={"Before launch":BLUE,"Since launch":TEAL})
        fig.update_traces(textposition="outside",cliponaxis=False)
        chart(fig,"data_period",235,showlegend=False,xaxis_title=None,yaxis_title="Delivered orders")
        insight("Timezone matters",f'{number(cleaning["raw_utc_rows"])} raw UTC records; convert to IST before determining the night band.')
    with st.expander("Dataset inventory and schema"):
        inventory=pd.DataFrame([{"Table":n,"Records":v["rows"],"Attributes":v["columns"]} for n,v in tables.items()])
        compact_dataframe(inventory,hide_index=True,use_container_width=True)
        selected=st.selectbox("Explore table schema",list(tables),key="data_schema")
        compact_dataframe(pd.DataFrame(tables[selected]["schema"]),hide_index=True,use_container_width=True)
    with st.expander("Cost configuration and financial assumptions"):
        costs=overview["cost_configuration"]
        kpi_row([("Merchandise margin",f'{costs["gross_margin_on_goods"]*100:.0f}%',"On GMV less discounts"),
                 ("Packaging",f'₹{costs["packaging_cost_per_order"]:,.0f}',"Per order"),
                 ("Night store cost",f'₹{costs["night_store_cost_per_store_per_night_inr"]:,.0f}',"Per enabled store-night")])
        st.latex(r"\text{Net revenue}=0.22(\text{GMV}-\text{discount})+\text{delivery fee}")
        st.caption("Night is 00:00 up to, but not including, 04:00 IST. Launch: 28 September 2026.")
    with st.expander("All 12 business answers and SQL"):
        answers=load_report("business_answers.csv")
        i=st.selectbox("Business question",list(range(len(answers))),format_func=lambda i:answers.iloc[i]["question"],key="data_question")
        row=answers.iloc[i]
        st.write(row["answer"]);st.code(row["sql_query"],language="sql")
        st.download_button("All answers and queries",answers.to_csv(index=False),file_name="zippto_business_answers.csv",mime="text/csv")
    with st.expander("Independent validation checks"):
        verification=load_report("analysis_verification.csv")
        dashboard_validation=pd.read_csv(DATA_DIR/"dashboard_validation.csv")
        st.metric("Independent checks",len(verification))
        st.metric("Dashboard extraction checks passed",int(dashboard_validation.passed.sum()))
        compact_dataframe(verification,hide_index=True,use_container_width=True)
        compact_dataframe(dashboard_validation,hide_index=True,use_container_width=True)
    next_page("Continue to Business Health →","Business Health")
