# Contribution Statement: John Amon (Member 4)

## Files and functions I personally implemented
- `src/integration.py`: `_month_start`, `_scope`, `load_inputs`, `aggregate_events`, `_span`, `check_key`, `merge_checked`, `build_daily`, `build_monthly`, `run`
- `src/analysis.py` (Q2): `q2_load_monthly`, `q2_add_changes`, `q2_lag_table`, `q2_strongest_lag`, `run_question2`
- `src/visualization.py` (Q2): `_q2_save`, `plot_q2_lag_correlation`, `plot_q2_peso_vs_inflation`
- `data/processed/`: `integrated_daily.csv`, `integrated_monthly.csv`
- `notebooks/main.ipynb` (Member 4 section)
- `docs/data_sources.md`, `docs/integration_report.md`, `docs/responsibility_matrix.md`, `docs/references.md`

## Tests I wrote
- Integration produced 1,934 daily rows and 95 monthly rows (Jan 2019 – Nov 2026 after cleaning dropped the Dec 2026 stub)
- 8 weekend/holiday events had no matching daily rate and were reported as unmatched on daily dates
- 22/22 event-months matched on the monthly join
- 1 late-2026 inflation row (`2026-11-01`) is missing (`NaN` after the left join due to the 5 Nov 2026 PSA cutoff)
- Key checks (no null or duplicate keys), cardinality validation, and row-count assertions all passed
- Q2 Pearson peak at lag 6: `r = 0.2861`, `p = 0.0072` (`n = 87`)
- Q2 Spearman peak at lag 1: `rho = 0.2528`, `p = 0.0150` (`n = 92`)
- Manual edge-case checks on missing inflation values, duplicate keys, and lag-shifting boundaries (formal pytest integration tests assigned to Member 3)

## How my code was checked
- Assertions and pandas `validate=` in `src/integration.py`, with logged row counts and unmatched records
- Reviewed and verified for compatibility with cleaned outputs by Lance Wesley Santos (Member 3)

## Code I reviewed
- Erin's `src/acquisition.py` loaders and Q1 analysis/visualization code, which my integration and Q2 code build on
- Lance's `src/cleaning.py` integration compatibility (`bsp_monthly_cleaned.csv` schema and `avg_rate` column alignment)

## What I will explain in the video
- How the daily rate, monthly inflation, and events are merged, and the Question 2 findings
