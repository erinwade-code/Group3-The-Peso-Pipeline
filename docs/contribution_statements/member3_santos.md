# Member 3 – Lance Santos

## Individual Contribution Statement

### Files and Functions Implemented
- `src/cleaning.py`
  - Implemented cleaning functions for daily BSP exchange rates, monthly BSP exchange rates, PSA inflation, and geopolitical events.
  - Standardized date, numeric, and text columns.
  - Removed duplicate records and records missing essential fields.
  - Preserved non-essential missing values.
  - Implemented `clean_all()` to coordinate cleaning and export processed datasets.
  - Generated before-and-after data quality statistics.

### Tests Written
- `tests/test_cleaning.py`
- Created six tests covering duplicate removal, invalid values, missing data, text standardization, and missing required columns.

### Documentation
- Generated `docs/quality_report.md` containing before-and-after data quality counts.

### Verification
- Successfully compiled `src/cleaning.py`.
- Successfully executed the cleaning pipeline.
- All six currently collected pytest tests passed.

### Integration
- Provided cleaned datasets in `data/processed/` for use by the integration module.