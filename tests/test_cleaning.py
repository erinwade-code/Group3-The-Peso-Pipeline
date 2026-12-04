
import pandas as pd
import pytest

from src.cleaning import (
    clean_daily_rates,
    clean_bsp_monthly,
    clean_inflation,
    clean_events,
)


def test_clean_daily_rates_removes_duplicates_and_invalid_rows():
    df = pd.DataFrame({
        "date": [
            "2026-01-01",
            "2026-01-01",
            "invalid-date",
            "2026-01-02",
        ],
        "usd_php": [58.5, 58.5, 59.0, "invalid"],
    })

    result = clean_daily_rates(df)

    assert len(result) == 1
    assert result.iloc[0]["usd_php"] == 58.5
    assert pd.notna(result.iloc[0]["date"])


def test_clean_bsp_monthly_removes_empty_rate_rows():
    df = pd.DataFrame({
        "month": ["2026-01-01", "2026-02-01"],
        "avg_rate": [58.5, None],
        "eop_rate": [58.7, None],
    })

    result = clean_bsp_monthly(df)

    assert len(result) == 1
    assert result.iloc[0]["avg_rate"] == 58.5


def test_clean_inflation_preserves_missing_values():
    df = pd.DataFrame({
        "month": ["2026-01-01", "2026-02-01"],
        "inflation_pct": [2.0, None],
    })

    result = clean_inflation(df)

    assert len(result) == 2
    assert pd.isna(result.iloc[1]["inflation_pct"])


def test_clean_events_standardizes_text():
    df = pd.DataFrame({
        "date": ["2026-01-01"],
        "event_type": ["  Political    Conflict  "],
        "event_description": ["  Sample   event  "],
        "event_severity": [3],
    })

    result = clean_events(df)

    assert result.iloc[0]["event_type"] == "Political Conflict"
    assert result.iloc[0]["event_description"] == "Sample event"


def test_clean_daily_rates_rejects_missing_columns():
    df = pd.DataFrame({
        "date": ["2026-01-01"]
    })

    with pytest.raises(ValueError):
        clean_daily_rates(df)


def test_clean_events_removes_missing_essential_fields():
    df = pd.DataFrame({
        "date": ["2026-01-01", "2026-01-02"],
        "event_type": ["Conflict", None],
        "event_description": ["Sample event", "Another event"],
        "event_severity": [3, 2],
    })

    result = clean_events(df)

    assert len(result) == 1
    assert result.iloc[0]["event_type"] == "Conflict"
