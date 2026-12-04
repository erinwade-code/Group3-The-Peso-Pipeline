# MEMBER 1
"""Automated pytest suite for src/validation.py."""

import logging
import numpy as np
import pandas as pd
import pytest

from src.acquisition import (
    load_bsp_daily,
    load_bsp_monthly,
    load_events,
    load_inflation,
)
from src.validation import (
    IntegrityValidationError,
    PipelineValidationError,
    SchemaValidationError,
    ValueRangeError,
    configure_logging,
    validate_all,
    validate_bsp_daily,
    validate_bsp_monthly,
    validate_daily_vs_monthly,
    validate_events,
    validate_inflation,
    validate_schema,
)


def test_real_raw_datasets_pass_validate_all():
    daily = load_bsp_daily()
    monthly = load_bsp_monthly()
    inflation = load_inflation()
    events = load_events()

    report = validate_all(daily, monthly, inflation, events)
    assert len(report) == 5
    assert (report["status"] == "PASS").all()
    assert set(report["dataset"]) == {
        "bsp_usdphp_daily",
        "bsp_usdphp_monthly",
        "psa_inflation_monthly",
        "geopolitical_events_timeline",
        "reconciliation_daily_vs_monthly",
    }


def test_exception_inheritance():
    assert issubclass(SchemaValidationError, PipelineValidationError)
    assert issubclass(ValueRangeError, PipelineValidationError)
    assert issubclass(IntegrityValidationError, PipelineValidationError)


def test_validate_schema_rejects_non_dataframe_and_empty():
    with pytest.raises(SchemaValidationError):
        validate_schema([1, 2, 3], "bad_input", ["date"])

    empty_df = pd.DataFrame(columns=["date", "usd_php"])
    with pytest.raises(SchemaValidationError):
        validate_bsp_daily(empty_df)


def test_validate_bsp_daily_missing_column_and_wrong_dtype():
    missing_col = pd.DataFrame({"date": pd.to_datetime(["2024-01-02"])})
    with pytest.raises(SchemaValidationError):
        validate_bsp_daily(missing_col)

    wrong_dtype = pd.DataFrame({"date": ["2024-01-02"], "usd_php": [55.5]})
    with pytest.raises(SchemaValidationError):
        validate_bsp_daily(wrong_dtype)

    bool_col = pd.DataFrame({"date": pd.to_datetime(["2024-01-02"]), "usd_php": [True]})
    with pytest.raises(SchemaValidationError):
        validate_bsp_daily(bool_col)


def test_validate_bsp_daily_duplicates_missing_and_bounds():
    dup_df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-02"]),
            "usd_php": [55.5, 55.6],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_bsp_daily(dup_df)

    nan_df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-03"]),
            "usd_php": [55.5, np.nan],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_bsp_daily(nan_df)

    bad_rate = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02"]),
            "usd_php": [-5.0],
        }
    )
    with pytest.raises(ValueRangeError):
        validate_bsp_daily(bad_rate)

    bad_year = pd.DataFrame(
        {
            "date": pd.to_datetime(["2015-01-02"]),
            "usd_php": [45.0],
        }
    )
    with pytest.raises(ValueRangeError):
        validate_bsp_daily(bad_year)


def test_validate_bsp_monthly_month_start_and_missing_limit():
    bad_day = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-15"]),
            "avg_rate": [56.0],
            "eop_rate": [56.1],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_bsp_monthly(bad_day)

    too_many_nans = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01", "2024-02-01"]),
            "avg_rate": [56.0, np.nan],
            "eop_rate": [56.1, np.nan],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_bsp_monthly(too_many_nans, max_missing_fraction=0.05)


def test_validate_inflation_bounds_and_duplicates():
    bad_inf = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01"]),
            "inflation_pct": [99.9],
        }
    )
    with pytest.raises(ValueRangeError):
        validate_inflation(bad_inf)

    dup_inf = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01", "2024-01-01"]),
            "inflation_pct": [3.5, 3.6],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_inflation(dup_inf)


def test_validate_events_severity_and_blank_strings():
    bad_sev = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02"]),
            "event_type": ["conflict"],
            "event_description": ["Sample event"],
            "event_severity": [11],
        }
    )
    with pytest.raises(ValueRangeError):
        validate_events(bad_sev)

    float_sev = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02"]),
            "event_type": ["conflict"],
            "event_description": ["Sample event"],
            "event_severity": [8.5],
        }
    )
    with pytest.raises(ValueRangeError):
        validate_events(float_sev)

    blank_text = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02"]),
            "event_type": ["   "],
            "event_description": ["Sample event"],
            "event_severity": [8],
        }
    )
    with pytest.raises(IntegrityValidationError):
        validate_events(blank_text)


def test_validate_daily_vs_monthly_detects_mismatch():
    dates = pd.date_range("2024-01-01", periods=15, freq="D")
    daily = pd.DataFrame({"date": dates, "usd_php": [55.0] * 15})
    monthly_good = pd.DataFrame(
        {"month": pd.to_datetime(["2024-01-01"]), "avg_rate": [55.0], "eop_rate": [55.0]}
    )
    res = validate_daily_vs_monthly(daily, monthly_good)
    assert res["status"] == "PASS"

    monthly_bad = pd.DataFrame(
        {"month": pd.to_datetime(["2024-01-01"]), "avg_rate": [58.0], "eop_rate": [58.0]}
    )
    with pytest.raises(IntegrityValidationError):
        validate_daily_vs_monthly(daily, monthly_bad, tol=1e-3)


def test_configure_logging_creates_file_without_duplicate_handlers(tmp_path):
    log_file = tmp_path / "pipeline.log"
    configure_logging(level=logging.INFO, log_file=log_file)
    configure_logging(level=logging.INFO, log_file=log_file)

    resolved = str(log_file.resolve())
    root = logging.getLogger()
    matching = [
        h
        for h in root.handlers
        if isinstance(h, logging.FileHandler) and getattr(h, "baseFilename", None) == resolved
    ]
    assert len(matching) == 1
    assert log_file.exists()

    # Clean up temporary file handler from root logger
    for h in matching:
        root.removeHandler(h)
        h.close()
