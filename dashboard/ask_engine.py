import json
import re
from difflib import SequenceMatcher

import pandas as pd


def normalise(text):

    return re.sub(
        r"[^a-z0-9\s]",
        " ",
        str(text).lower()
    ).strip()


def detect_city(question):

    aliases = {
        "Bengaluru": [
            "bengaluru", "bangalore", "blr"
        ],
        "Mumbai": [
            "mumbai", "bombay"
        ],
        "Hyderabad": [
            "hyderabad", "hyd"
        ],
        "Gurugram": [
            "gurugram", "gurgaon"
        ]
    }

    question = normalise(question)

    for city, names in aliases.items():

        for name in names:

            if re.search(
                rf"\b{re.escape(name)}\b",
                question
            ):

                return city

    return None


def answer_city_question(question, data):

    city = detect_city(question)

    if city is None:
        return None

    q = normalise(question)

    # City-specific answers currently support night
    # orders and contribution only.
    if any(word in q for word in [
        "daytime", "day orders", "refund",
        "repeat", "forecast", "conversion", "aov"
    ]):
        return None

    if not any(word in q for word in [
        "margin", "profit", "loss",
        "orders", "contribution", "performance"
    ]):
        return None

    ledger = data["store_nights"]

    selected = ledger.loc[
        ledger["city"] == city
    ]

    orders = selected["night_orders"].sum()

    contribution = selected[
        "contribution_margin"
    ].sum()

    margin_per_order = (
        contribution / orders
        if orders > 0 else 0
    )

    return {
        "answer": (
            f"{city} recorded {orders:,} delivered night "
            f"orders during the eight post-launch weeks. "
            f"Total contribution was ₹{contribution:,.2f}, "
            f"with contribution per order of "
            f"₹{margin_per_order:,.2f}."
        ),
        "source": "Complete store-night ledger",
        "sql": None
    }


def answer_question(question, data, answers):

    q = normalise(question)

    # Reject unsupported scopes rather than silently
    # substituting full-period answers.
    if re.search(
        r"\b(week \d+|yesterday|today|last month|"
        r"last week|specific store)\b",
        q
    ):

        return unsupported_answer()

    city_answer = answer_city_question(
        question,
        data
    )

    if city_answer is not None:

        return city_answer

    if detect_city(question) is not None:

        return unsupported_answer()

    if "forecast" in q or "prediction" in q:

        return {
            "answer": (
                "Open Strategy & Forecasting Lab for "
                "the validated four-week city-wise forecast "
                "and model performance comparison."
            ),
            "source": "Forecasting reports",
            "sql": None
        }

    if (
        "daytime" in q
        and any(word in q for word in [
            "impact", "spillover", "improve", "sales"
        ])
    ):

        return {
            "answer": (
                "The supplementary randomised analysis "
                "did not detect a statistically significant "
                "positive daytime ordering spillover "
                "(p = 0.1252)."
            ),
            "source": (
                "reports/experiment/daytime_spillover_test.csv"
            ),
            "sql": None
        }

    if (
        "free delivery" in q
        or "subsidy" in q
        or "experiment" in q
    ):

        return {
            "answer": (
                "Free delivery increased night order "
                "frequency by 14.85%, but reduced variable "
                "contribution per assigned customer by "
                "30.96%. The observed weekly treatment "
                "lift declined substantially over time."
            ),
            "source": "Validated experiment analysis",
            "sql": None
        }

    if "why" in q and any(
        word in q for word in [
            "loss", "losing", "unprofitable"
        ]
    ):

        ledger = data["store_nights"]

        variable = ledger["variable_margin"].sum()
        fixed = ledger["fixed_store_cost"].sum()
        margin = ledger["contribution_margin"].sum()

        return {
            "answer": (
                f"Night orders generated ₹{variable:,.2f} "
                f"in variable contribution, but incurred "
                f"₹{fixed:,.2f} in fixed store costs. "
                f"The resulting contribution was "
                f"₹{margin:,.2f}."
            ),
            "source": "Complete store-night ledger",
            "sql": None
        }

    if (
        "recommend" in q
        or "strategy" in q
        or "shut down" in q
    ):

        return {
            "answer": (
                "Restructure Night Owl rather than "
                "continue unchanged or immediately close "
                "all operations. Test targeted incentives, "
                "selective store restructuring and "
                "genuinely avoidable operating cost savings."
            ),
            "source": "Final Verdict management analysis",
            "sql": None
        }

    # Retrieve the closest validated business question.
    scores = []

    for _, row in answers.iterrows():

        candidate = normalise(row["question"])

        score = SequenceMatcher(
            None, q, candidate
        ).ratio()

        scores.append((score, row))

    if not scores:

        return unsupported_answer()

    score, best = max(
        scores,
        key=lambda item: item[0]
    )

    if score < 0.65:

        return unsupported_answer()

    raw_answer = best["answer"]

    try:

        parsed = json.loads(raw_answer)

        if isinstance(parsed, list):

            table = pd.DataFrame(parsed)

        elif isinstance(parsed, dict):

            table = pd.DataFrame([parsed])

        else:

            table = None

    except (ValueError, TypeError):

        table = None

    return {
        "answer": (
            f"Closest validated question: "
            f"{best['question']}"
        ),
        "table": table,
        "raw_answer": (
            raw_answer if table is None else None
        ),
        "source": "Validated business question report",
        "sql": best.get("sql_query")
    }


def unsupported_answer():

    return {
        "answer": (
            "I could not confidently match this question "
            "to a supported analytical query. Try asking "
            "about night contribution, city performance, "
            "free delivery, daytime spillover or one of "
            "the twelve validated business questions."
        ),
        "source": None,
        "sql": None
    }