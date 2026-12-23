
from pathlib import Path
import re
import json
import duckdb
import pandas as pd

# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"

SQL_PATH = ROOT / "sql" / "business_questions.sql"

REPORTS = ROOT / "reports"

RESULTS = REPORTS / "business_questions"

RESULTS.mkdir(parents=True, exist_ok=True)

if not DB_PATH.exists():
    raise FileNotFoundError(DB_PATH)


# ==================================================
# 2. READ AND SEPARATE SQL QUERIES
# ==================================================

sql_text = SQL_PATH.read_text(encoding="utf-8")

# Split using question headings such as -- Q1:
sections = re.split(
    r"(?m)^-- Q(\d+):\s*",
    sql_text
)

questions = []

for i in range(1, len(sections), 2):

    question_number = int(sections[i])

    content = sections[i + 1]

    heading, query = content.split("\n", 1)

    questions.append({
        "number": question_number,
        "question": heading.strip(),
        "query": query.strip()
    })

assert [q["number"] for q in questions] == list(
    range(1, 13)
), "Expected exactly 12 questions in sequence"


# ==================================================
# 3. EXECUTE ALL BUSINESS QUERIES
# ==================================================

conn = duckdb.connect(
    str(DB_PATH),
    read_only=True
)

answers = []

try:

    print("\n===== BUSINESS QUESTION ANALYSIS =====")

    for question in questions:

        number = question["number"]
        heading = question["question"]
        query = question["query"]

        print(f"\n{'=' * 60}")
        print(f"Q{number}: {heading}")
        print("=" * 60)

        result = conn.execute(query).df()

        assert not result.empty, (
            f"Question {number} returned no results"
        )

        print(result.to_string(index=False))

        # Export individual question results
        result.to_csv(
            RESULTS / f"q{number:02d}.csv",
            index=False
        )

        # Store each question, query and answer
        answers.append({
            "question_number": number,
            "question": heading,
            "answer": result.to_json(
                orient="records",
                double_precision=10
            ),
            "sql_query": query
        })

    # ==============================================
    # 4. CONSOLIDATED ANSWER TABLE
    # ==============================================

    answer_table = pd.DataFrame(answers)

    answer_table.to_csv(
        REPORTS / "business_answers.csv",
        index=False
    )

    # ==============================================
    # 5. HUMAN-READABLE MARKDOWN REPORT
    # ==============================================

    report_lines = [
        "# Zippto: Mandatory Business Questions",
        "",
        "All monetary values are in INR.",
        "",
        "Analysis uses validated delivered orders.",
        "",
        "Night delivery: 00:00–04:00 IST.",
        "",
        "Post-launch period: 28 September to "
        "22 November 2026.",
        ""
    ]

    for answer in answers:

        number = answer["question_number"]

        result = pd.DataFrame(
            json.loads(answer["answer"])
        )

        report_lines.extend([
            f"## Q{number}: {answer['question']}",
            "",
            "### SQL Query",
            "",
            "```sql",
            answer["sql_query"],
            "```",
            "",
            "### Result",
            ""
        ])

        # Create Markdown table without
        # requiring additional libraries.
        columns = result.columns.tolist()

        report_lines.append(
            "| " + " | ".join(columns) + " |"
        )

        report_lines.append(
            "| " + " | ".join(
                ["---"] * len(columns)
            ) + " |"
        )

        for row in result.itertuples(
            index=False,
            name=None
        ):

            report_lines.append(
                "| " + " | ".join(
                    str(value) for value in row
                ) + " |"
            )

        report_lines.append("")

    (REPORTS / "business_answers.md").write_text(
        "\n".join(report_lines),
        encoding="utf-8"
    )

    print("\n===== EXPORT SUMMARY =====")

    print(f"Questions answered: {len(answers)}/12")

    print("Individual results:", RESULTS)

    print(
        "Consolidated CSV:",
        REPORTS / "business_answers.csv"
    )

    print(
        "Markdown report:",
        REPORTS / "business_answers.md"
    )

    print("\nBusiness analysis completed successfully.")

finally:

    conn.close()
