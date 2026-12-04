# Data Quality Report

## Cleaning Summary

The following datasets were cleaned using the Member 3 cleaning module.

| Dataset | Rows Before | Rows After | Duplicates Found | Rows Removed | Missing Before | Missing After |
|---|---:|---:|---:|---:|---:|---:|
| Daily BSP Rates | 1934 | 1934 | 0 | 0 | 0 | 0 |
| Monthly BSP Rates | 96 | 95 | 0 | 1 | 2 | 0 |
| PSA Inflation | 96 | 96 | 0 | 0 | 2 | 2 |
| Geopolitical Events | 23 | 23 | 0 | 0 | 0 | 0 |

## Cleaning Procedures

- Converted date columns into datetime format.
- Converted numeric columns using numeric parsing.
- Standardized text by removing excess whitespace.
- Removed duplicate records.
- Removed records missing essential fields.
- Preserved non-essential missing values as NaN.

## Notes

Missing values were not automatically replaced with zero to avoid distorting the analysis.
