## Day 3 — Experimental Analysis and Decision-Support Dashboard

### Experimental Analysis
- Completed intention-to-treat analysis of 42,000 randomly assigned customers.
- Evaluated randomisation balance, conversion, order frequency, AOV and contribution margin.
- Applied confidence intervals, hypothesis testing and Holm multiple-testing correction.
- Investigated novelty effects, customer retention and daytime ordering spillover.
- Conducted refund sensitivity analysis.

### Dashboard Development
- Developed a modular Streamlit dashboard using Plotly visualisations.
- Prepared deployment-ready analytical aggregates without exposing individual customer identifiers.
- Implemented a reusable KPI engine supporting city, hour band, week and experiment group filters.
- Added store-level and hourly drill-down capabilities.
- Developed Introduction, Data Overview, Business Health, Geographic Intelligence, Financial Diagnosis and Growth & Experiment pages.
- Added interactive profitability and delivery incentive simulators.

### Key Findings
- Free delivery increased night order frequency by 14.85%.
- Variable contribution per assigned customer declined by 30.96%.
- Estimated incremental variable contribution impact was negative ₹2.63 lakh.
- Weekly treatment lift declined from 36.57% to approximately zero.
- No statistically significant positive daytime spillover was detected.
- Hyderabad and Gurugram account for approximately 83.8% of night contribution losses.

### Preliminary Business Recommendation
The financial evidence supports the CFO's concerns. However, positive variable contribution before fixed store costs suggests that selective operational restructuring and targeted customer incentives warrant further investigation.

### Validation
- Dashboard data preparation: 10/10 validation checks passed.
- KPI engine: baseline testing completed.
- Full dashboard integration testing remains in progress.

### Next Milestone
Implement four-week demand forecasting, operational strategy simulation, final management recommendations and a natural-language analytical assistant.