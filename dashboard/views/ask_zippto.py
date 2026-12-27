import streamlit as st
import plotly.express as px
from dashboard.ask_engine import answer_question,detect_city
from dashboard.data_loader import load_report
from dashboard.presentation import chart,insight,RED,TEAL,money,compact_dataframe

def submit_question(question,data,answers):
    result=answer_question(question,data,answers)
    st.session_state["zippto_messages"].append({"question":question,"result":result})

def render(data):
    st.title("Ask Zippto")
    st.caption("An evidence-grounded way for stakeholders to explore the verified results.")
    answers=load_report("business_answers.csv")
    if "zippto_messages" not in st.session_state:
        st.session_state["zippto_messages"]=[]
    left,right=st.columns([1.5,1])
    with right,st.container(border=True):
        st.subheader("Suggested questions")
        examples=[
           str(answers.loc[answers.question_number.eq(7),"question"].iloc[0]),
           "Why is Night Owl losing money?",
           "Did free delivery work?",
           "What is the margin in Bengaluru?",
           "Did night engagement improve daytime sales?",
           "What strategy should management adopt?",
           "What is the forecast?"
        ]
        for i,q in enumerate(examples):
            st.button(q,key=f"ask_suggested_{i}",use_container_width=True,
                      on_click=submit_question,args=(q,data,answers))
        with st.expander("All 12 validated business questions"):
            q=st.selectbox("Select question",answers.question.tolist(),key="ask_exact_question")
            st.button("Retrieve answer",key="ask_exact",on_click=submit_question,args=(q,data,answers))
        st.divider()
        insight("Evidence rules","Deterministic query matching uses validated results. No external LLM and no arbitrary SQL execution.")
        st.caption("Actuals and model forecasts are separate. Unsupported questions are declined rather than fabricated.")
    with left,st.container(border=True):
        st.subheader("Ask the data")
        st.button("Clear conversation",key="ask_clear",on_click=lambda:st.session_state.update(zippto_messages=[]))
        if not st.session_state["zippto_messages"]:
            st.caption("Choose a suggested question or enter your own.")
        for i,message in enumerate(st.session_state["zippto_messages"]):
            with st.chat_message("user"):
                st.write(message["question"])
            with st.chat_message("assistant"):
                result=message["result"]
                st.write(result["answer"])
                table=result.get("table")
                if table is not None:
                    compact_dataframe(table)
                if result.get("raw_answer") is not None:st.write(result["raw_answer"])
                # The chart is added only when the answer is the supported worst-city question.
                q7=str(answers.loc[answers.question_number.eq(7),"question"].iloc[0])
                if result["answer"] == f"Closest validated question: {q7}":
                    c=data["store_nights"].groupby("city",as_index=False).agg(orders=("night_orders","sum"),margin=("contribution_margin","sum"))
                    c["margin_per_order"]=c.margin/c.orders
                    c=c.sort_values("margin_per_order")
                    fig=px.bar(c,x="margin_per_order",y="city",orientation="h",text=c.margin_per_order.map(money),color_discrete_sequence=[RED])
                    fig.update_traces(textposition="outside",cliponaxis=False)
                    chart(fig,f"ask_city_{i}",230,xaxis_title="Contribution / order (₹)",yaxis_title=None)
                if result.get("source"):st.caption("Source: "+result["source"])
                if result.get("sql"):
                    with st.expander("Underlying SQL"):
                        st.code(result["sql"],language="sql")
        question=st.chat_input("Ask a question about Zippto Night Owl",key="ask_chat_input")
        if question:
            submit_question(question,data,answers)
            st.rerun()
