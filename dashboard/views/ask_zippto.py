import streamlit as st

from dashboard.ask_engine import answer_question
from dashboard.data_loader import load_report


def render(data):

    st.title("Ask Zippto")

    st.caption(
        "Natural-language access to validated "
        "business insights."
    )

    answers = load_report(
        "business_answers.csv"
    )

    if "zippto_messages" not in st.session_state:

        st.session_state["zippto_messages"] = []

    st.info(
        "This assistant uses deterministic query matching "
        "and validated analytical results. It does not "
        "generate arbitrary SQL or use an external LLM."
    )

    examples = [

        "Why is Night Owl losing money?",

        "What is the margin in Bengaluru?",

        "Did free delivery work?",

        "Did night engagement improve daytime sales?",

        "What strategy should management adopt?"

    ]

    selected = st.selectbox(
        "Suggested questions",
        ["Select a question"] + examples
    )

    if st.button(
        "Ask selected question",
        disabled=(selected == "Select a question")
    ):

        submit_question(
            selected,
            data,
            answers
        )

    with st.expander(
        "All twelve validated business questions"
    ):

        st.dataframe(
            answers[["question"]],
            hide_index=True,
            use_container_width=True
        )

        exact_question = st.selectbox(
            "Select a validated question",
            answers["question"].tolist()
        )

        if st.button("Retrieve validated answer"):

            submit_question(
                exact_question,
                data,
                answers
            )

    if st.button("Clear conversation"):

        st.session_state["zippto_messages"] = []

        st.rerun()

    for message in st.session_state["zippto_messages"]:

        with st.chat_message("user"):

            st.write(message["question"])

        with st.chat_message("assistant"):

            result = message["result"]

            st.write(result["answer"])

            table = result.get("table")

            if table is not None:

                st.dataframe(
                    table,
                    hide_index=True
                )

            if result.get("raw_answer") is not None:

                st.write(result["raw_answer"])

            if result.get("source"):

                st.caption(
                    f"Source: {result['source']}"
                )

            if result.get("sql"):

                with st.expander(
                    "View underlying SQL query"
                ):

                    st.code(
                        result["sql"],
                        language="sql"
                    )

    question = st.chat_input(
        "Ask a question about Zippto Night Owl"
    )

    if question:

        submit_question(
            question,
            data,
            answers
        )

        st.rerun()


def submit_question(question, data, answers):

    result = answer_question(
        question,
        data,
        answers
    )

    st.session_state["zippto_messages"].append({

        "question": question,

        "result": result

    })