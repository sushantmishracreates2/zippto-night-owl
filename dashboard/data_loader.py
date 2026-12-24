from pathlib import Path
import json

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "dashboard_data"
REPORTS_DIR = ROOT / "reports"


@st.cache_data(show_spinner=False)
def load_parquet(filename):

    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(path)

    return pd.read_parquet(path)


@st.cache_data(show_spinner=False)
def load_json(filename):

    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


@st.cache_data(show_spinner=False)
def load_report(relative_path):

    path = REPORTS_DIR / relative_path

    return pd.read_csv(path)


def load_dashboard_data():

    return {
        "orders": load_parquet(
            "order_metrics.parquet"
        ),

        "repeat": load_parquet(
            "repeat_metrics.parquet"
        ),

        "store_nights": load_parquet(
            "store_nights.parquet"
        ),

        "daily": load_parquet(
            "daily_metrics.parquet"
        ),

        "stores": load_parquet(
            "store_directory.parquet"
        ),

        "experiment_weekly": load_parquet(
            "experiment_weekly.parquet"
        ),

        "overview": load_json(
            "dataset_overview.json"
        )
    }