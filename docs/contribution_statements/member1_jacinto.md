# Contribution Statement: Neo Carl Jacinto (Member 1)

## Files and functions I personally implemented
- src/validation.py: configure_logging, custom exceptions (PipelineValidationError, SchemaValidationError, ValueRangeError, IntegrityValidationError), generic checks (validate_schema, validate_no_duplicates, validate_missing, validate_bounds, validate_date_range, validate_non_empty_strings), dataset validators (validate_bsp_daily, validate_bsp_monthly, validate_inflation, validate_events), cross-file reconciliation (validate_daily_vs_monthly), and validate_all
- requirements.txt: re-encoded from UTF-16 to UTF-8, added Python version documentation, pinned required packages, and added missing scipy dependency
- docs/data_dictionary.md: column-level data dictionary with one table per dataset plus derived Q1 columns
- docs/responsibility_matrix.md: added Member 1 work distribution entry
- notebooks/main.ipynb and notebooks/main.html: added Member 1 data validation section, executed the full notebook, and exported HTML
- Defect and debug fixes across src/acquisition.py, src/analysis.py, src/visualization.py, and README.md

## Tests I wrote
- tests/test_validation.py: 10 pytest tests covering all four raw dataset validators, custom exception triggers (missing columns, wrong dtypes, out-of-range values, duplicate keys, missing-value thresholds, non-month-start dates, blank strings), logging handler deduplication, and daily-vs-monthly BSP reconciliation
- tests/test_pipeline_fixes.py: 5 regression tests checking UTF-8 encoding and scipy in requirements.txt, unsorted DataFrame plotting in plot_usdphp_trend, input guards in src/analysis.py and src/acquisition.py, and known-value checks from scratch_check.py

## How my code was checked
- Ran `python -m pytest -v` locally and confirmed all 15 tests pass
- Executed `validate_all()` on all four raw files in data/raw/ and verified all 95 overlapping BSP daily and monthly averages match within 2.84e-14 PHP
- Ran notebooks/main.ipynb from top to bottom with zero errors and checked the exported notebooks/main.html
- Peer-reviewed by [insert groupmate's name] via GitHub pull request

## Code I reviewed
- Reviewed Erin Wade Acuna's src/acquisition.py, Q1 src/analysis.py, and Q1 src/visualization.py; confirmed daily-to-monthly reconciliation and fixed edge-case bugs (unsorted rolling-average plot error, missing scipy pin, UTF-16 requirements.txt, duplicate README setup section, and pytest test discovery)

## What I will explain in the video
How src/validation.py checks schemas, value bounds, data integrity, and cross-file reconciliation using custom exceptions and logging, along with the main bugs caught during debugging