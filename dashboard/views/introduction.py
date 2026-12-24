import streamlit as st


def navigate_to_data():

    st.session_state["navigation"] = "Data Overview"


def render():

    st.html("""
<div class="hero">

    <div style="font-size: 48px; margin-bottom: 10px;">
        🌙
    </div>

    <div class="eyebrow">
        THE NIGHT OWL INVESTIGATION
    </div>

    <h1>Growth after midnight.</h1>

    <p style="font-size: 1.6rem; margin-bottom: 20px;">
        But at what cost?
    </p>

    <p style="max-width: 700px; margin: auto;">
        An evidence-driven investigation into the
        financial sustainability of Zippto's
        midnight delivery operations.
    </p>

</div>
""")

    st.write("")

    left, right = st.columns(2)

    with left:

        st.html("""
<div class="perspective-card cfo-card">

    <div class="perspective-label">
        FINANCIAL PERSPECTIVE
    </div>

    <h2>The CFO</h2>

    <h3>Night operations are burning cash.</h3>

    <p>
        Are additional operating costs making
        midnight delivery financially unsustainable?
    </p>

</div>
""")

    with right:

        st.html("""
<div class="perspective-card growth-card">

    <div class="perspective-label">
        GROWTH PERSPECTIVE
    </div>

    <h2>The Growth Team</h2>

    <h3>Customers are developing habits.</h3>

    <p>
        Can repeated customer engagement justify
        the short-term investment?
    </p>

</div>
""")

    st.write("")

    columns = st.columns(4)

    columns[0].metric(
        "Observation period",
        "16 weeks"
    )

    columns[1].metric(
        "Cities",
        "4"
    )

    columns[2].metric(
        "Customers",
        "42,000"
    )

    columns[3].metric(
        "Delivered orders",
        "316,981"
    )

    st.html("""
<div style="
    text-align: center;
    padding: 20px 0 8px 0;
">
    <h3>One business. Two perspectives.</h3>

    <p style="color: #64748B;">
        Explore the evidence, investigate the losses,
        and discover a path towards sustainable growth.
    </p>
</div>
""")

    _, centre, _ = st.columns([2, 1, 2])

    with centre:

        st.button(
            "Let's Go →",
            type="primary",
            use_container_width=True,
            on_click=navigate_to_data
        )