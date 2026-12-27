import streamlit as st

from dashboard.kpi_engine import DashboardFilters


def render_filters(stores):

    label, reset = st.columns([5,1])
    label.markdown("#### Analysis filters")
    def reset_filters():
        for key, value in {
            "filter_city":"All", "filter_hour_band":"Night", "filter_week":"All",
            "filter_experiment":"All", "filter_store":"All", "filter_hour":"All"
        }.items():
            st.session_state[key]=value
    reset.button("Reset filters", on_click=reset_filters,
                 key="reset_analysis_filters", use_container_width=True)
    columns = st.columns(4)

    with columns[0]:

        city = st.selectbox(
            "City",
            [
                "All",
                "Bengaluru",
                "Gurugram",
                "Hyderabad",
                "Mumbai"
            ],
            key="filter_city"
        )

    with columns[1]:

        hour_band = st.selectbox(
            "Hour band",
            ["All", "Day", "Night"],
            index=2,
            key="filter_hour_band"
        )

    with columns[2]:

        week = st.selectbox(
            "Week",
            ["All"] + [
                str(i) for i in range(9, 17)
            ],

            format_func=lambda x: (
                "All weeks"
                if x == "All"
                else f"Week {int(x) - 8}"
            ),

            key="filter_week"
        )

    with columns[3]:

        experiment_group = st.selectbox(
            "Experiment group",
            ["All", "control", "free_delivery"],

            format_func=lambda x: {
                "All": "All groups",
                "control": "Control",
                "free_delivery": "Free delivery"
            }[x],

            key="filter_experiment"
        )

    with st.expander("Advanced drill-down"):

        left, right = st.columns(2)

        available_stores = stores.copy()

        if city != "All":

            available_stores = available_stores[
                available_stores["city"] == city
            ]

        if hour_band == "Night":

            available_stores = available_stores[
                available_stores["night_enabled"]
            ]

        store_options = ["All"] + sorted(
            available_stores["store_id"].tolist()
        )

        if (
            st.session_state.get("filter_store")
            not in store_options
        ):

            st.session_state["filter_store"] = "All"

        with left:

            store_id = st.selectbox(
                "Store",
                store_options,
                key="filter_store"
            )

        if hour_band == "Night":
            hours = range(0, 4)

        elif hour_band == "Day":
            hours = range(4, 24)

        else:
            hours = range(24)

        hour_options = ["All"] + [
            str(hour) for hour in hours
        ]

        if (
            st.session_state.get("filter_hour")
            not in hour_options
        ):

            st.session_state["filter_hour"] = "All"

        with right:

            hour = st.selectbox(
                "Specific hour",
                hour_options,

                format_func=lambda x: (
                    "All hours"
                    if x == "All"
                    else (
                        f"{int(x):02d}:00 – "
                        f"{(int(x) + 1) % 24:02d}:00"
                    )
                ),

                key="filter_hour"
            )

    return DashboardFilters(

        city=city,

        hour_band=hour_band,

        week=week,

        experiment_group=experiment_group,

        store_id=store_id,

        hour=hour
    )