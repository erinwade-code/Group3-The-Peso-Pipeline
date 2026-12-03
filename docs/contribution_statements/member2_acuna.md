# Contribution Statement: Erin Wade Acuña (Member 2)

## Files and functions I personally implemented
- src/acquisition.py: file_fingerprint, load_raw_file, check_column_types, load_bsp_daily, load_bsp_monthly, load_inflation, load_events
- src/analysis.py (Q1): add_log_returns, to_monthly, yearly_summary, linear_trend, seasonality_by_month
- src/visualization.py (Q1): plot_usdphp_trend, plot_seasonality
- Raw data export into data/raw/; README; responsibility matrix

## Tests and verification I did
- Known-value checks for log returns and monthly averages (scratch_check.py)
- Daily rates averaged by month matched the BSP monthly average file for all 95 overlapping months
- Broke the loaders on purpose (missing file, missing column) and confirmed clear errors

## How my code was checked
Neo Carl Jacinto review

## Code I reviewed
Lance's cleaning code. His code was able to successfully clean and process the data from the raw datasets

## What I will explain in the video
How the BSP daily grid is reshaped, and the Question 1 findings