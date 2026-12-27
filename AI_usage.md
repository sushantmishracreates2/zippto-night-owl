## AI Judgment and Independent Verification

### Where AI Assisted

AI was used to support:

- Data exploration and ETL pipeline design.
- SQL query development and financial modelling.
- Experimental analysis methodology.
- Dashboard architecture and visualisation development.
- Forecasting model selection and backtesting design.
- Scenario simulation and management recommendation development.

### How AI Outputs Were Verified

- Data cleaning was validated through reconciliation checks, uniqueness assertions and foreign-key integrity checks.
- Business SQL results were independently reproduced using Pandas calculations.
- Financial results were reconciled against the complete store-night operating cost ledger.
- Experiment assignments, treatment compliance and baseline balance were checked before interpreting treatment effects.
- Dashboard aggregates and KPI calculations were validated against previously established analytical results.
- Forecasting used chronological backtesting rather than random train-test splitting.

### Where AI Was Incorrect

During initial data exploration, AI incorrectly reported 92,359 non-standard city-name records.

Independent inspection established that the correct raw count was 102,359. After exact duplicate removal, the corresponding count was 102,281.

The discrepancy was corrected using direct dataset calculations rather than accepting the AI-generated result.

### Human Judgment and Analytical Decisions

AI-generated recommendations were treated as hypotheses rather than final business decisions.

Particular care was taken to distinguish:

- Correlation from causal treatment effects.
- Allocated fixed costs from genuinely avoidable costs.
- Statistical significance from commercial significance.
- Forecasts from hypothetical management scenarios.
- Repeated purchasing during an experiment from permanent habit formation.

All final business conclusions must be supported by reproducible calculations and clearly documented assumptions.