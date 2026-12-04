# MEMBER 3

"""
Cleaning module for The Peso Pipeline.

Member 3: Lance
Cleans acquired datasets, records quality statistics,
and saves cleaned datasets to data/processed/.
"""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DOCS_DIR = PROJECT_ROOT / "docs"


def _clean_dataset(
    df,
    date_cols=None,
    numeric_cols=None,
    text_cols=None,
    duplicate_subset=None,
    required_cols=None,
):
    """Standardize columns, remove invalid rows and duplicates."""

    if df is None or not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot clean an empty DataFrame.")

    date_cols = date_cols or []
    numeric_cols = numeric_cols or []
    text_cols = text_cols or []
    required_cols = required_cols or []

    cleaned = df.copy()

    before_rows = len(cleaned)
    before_missing = int(cleaned.isna().sum().sum())
    duplicates_found = int(
        cleaned.duplicated(subset=duplicate_subset).sum()
    )

    # Check that requested columns exist.
    requested_cols = (
        date_cols + numeric_cols + text_cols + required_cols
    )

    missing_columns = [
        col for col in requested_cols
        if col not in cleaned.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Standardize dates.
    for col in date_cols:
        cleaned[col] = pd.to_datetime(
            cleaned[col], errors="coerce"
        )

    # Standardize numeric values.
    for col in numeric_cols:
        cleaned[col] = pd.to_numeric(
            cleaned[col], errors="coerce"
        )

    # Standardize text without changing its meaning.
    for col in text_cols:
        cleaned[col] = (
            cleaned[col]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .replace("", pd.NA)
        )

    # Remove records missing essential fields.
    if required_cols:
        cleaned = cleaned.dropna(subset=required_cols)

    # Remove duplicate records.
    cleaned = cleaned.drop_duplicates(
        subset=duplicate_subset,
        keep="first",
    )

    after_rows = len(cleaned)
    after_missing = int(cleaned.isna().sum().sum())

    stats = {
        "rows_before": before_rows,
        "rows_after": after_rows,
        "duplicates_found": duplicates_found,
        "rows_removed": before_rows - after_rows,
        "missing_before": before_missing,
        "missing_after": after_missing,
    }

    logger.info(
        "Cleaned dataset: %d -> %d rows; %d duplicates found",
        before_rows,
        after_rows,
        duplicates_found,
    )

    return cleaned.reset_index(drop=True), stats


def _clean_daily(df):
    """Clean daily BSP USD/PHP exchange rates."""
    return _clean_dataset(
        df,
        date_cols=["date"],
        numeric_cols=["usd_php"],
        duplicate_subset=["date"],
        required_cols=["date", "usd_php"],
    )


def clean_daily_rates(df):
    """Public cleaning function for daily exchange rates."""
    return _clean_daily(df)[0]


def _clean_monthly(df):
    """Clean monthly BSP exchange rates."""
    cleaned, stats = _clean_dataset(
        df,
        date_cols=["month"],
        numeric_cols=["avg_rate", "eop_rate"],
        duplicate_subset=["month"],
        required_cols=["month"],
    )

    # Keep rows where at least one rate is available.
    cleaned = cleaned.dropna(
        subset=["avg_rate", "eop_rate"],
        how="all",
    ).reset_index(drop=True)

    stats["rows_after"] = len(cleaned)
    stats["rows_removed"] = (
        stats["rows_before"] - len(cleaned)
    )
    stats["missing_after"] = int(
        cleaned.isna().sum().sum()
    )

    return cleaned, stats


def clean_bsp_monthly(df):
    """Public cleaning function for monthly BSP rates."""
    return _clean_monthly(df)[0]


def _clean_inflation(df):
    """Clean PSA monthly inflation data."""
    return _clean_dataset(
        df,
        date_cols=["month"],
        numeric_cols=["inflation_pct"],
        duplicate_subset=["month"],
        required_cols=["month"],
    )


def clean_inflation(df):
    """Public cleaning function for PSA inflation."""
    return _clean_inflation(df)[0]


def _clean_events(df):
    """Clean geopolitical event records."""
    return _clean_dataset(
        df,
        date_cols=["date"],
        numeric_cols=["event_severity"],
        text_cols=["event_type", "event_description"],
        duplicate_subset=None,
        required_cols=[
            "date",
            "event_type",
            "event_description",
        ],
    )


def clean_events(df):
    """Public cleaning function for geopolitical events."""
    return _clean_events(df)[0]


def _write_quality_report(reports):
    """Generate a Markdown report of before-and-after quality."""

    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Data Quality Report",
        "",
        "## Cleaning Summary",
        "",
        "The following datasets were cleaned using the "
        "Member 3 cleaning module.",
        "",
        "| Dataset | Rows Before | Rows After | "
        "Duplicates Found | Rows Removed | "
        "Missing Before | Missing After |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for name, stats in reports.items():
        lines.append(
            f"| {name} "
            f"| {stats['rows_before']} "
            f"| {stats['rows_after']} "
            f"| {stats['duplicates_found']} "
            f"| {stats['rows_removed']} "
            f"| {stats['missing_before']} "
            f"| {stats['missing_after']} |"
        )

    lines.extend([
        "",
        "## Cleaning Procedures",
        "",
        "- Converted date columns into datetime format.",
        "- Converted numeric columns using numeric parsing.",
        "- Standardized text by removing excess whitespace.",
        "- Removed duplicate records.",
        "- Removed records missing essential fields.",
        "- Preserved non-essential missing values as NaN.",
        "",
        "## Notes",
        "",
        "Missing values were not automatically replaced "
        "with zero to avoid distorting the analysis.",
        "",
    ])

    report_path = DOCS_DIR / "quality_report.md"
    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    logger.info("Quality report saved to %s", report_path)


def clean_all():
    """
    Load, clean, and export all four acquired datasets.

    Returns:
        dict: Cleaned DataFrames for integration.
    """

    # Import acquisition functions.
    from src.acquisition import (
        load_bsp_daily,
        load_bsp_monthly,
        load_inflation,
        load_events,
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Load datasets.
    daily = load_bsp_daily()
    monthly = load_bsp_monthly()
    inflation = load_inflation()
    events = load_events()

    # Clean datasets and collect quality statistics.
    daily, daily_stats = _clean_daily(daily)
    monthly, monthly_stats = _clean_monthly(monthly)
    inflation, inflation_stats = _clean_inflation(inflation)
    events, events_stats = _clean_events(events)

    datasets = {
        "daily_rates": daily,
        "bsp_monthly": monthly,
        "inflation": inflation,
        "events": events,
    }

    reports = {
        "Daily BSP Rates": daily_stats,
        "Monthly BSP Rates": monthly_stats,
        "PSA Inflation": inflation_stats,
        "Geopolitical Events": events_stats,
    }

    # Save cleaned datasets.
    for name, df in datasets.items():
        output_path = PROCESSED_DIR / f"{name}_cleaned.csv"
        df.to_csv(output_path, index=False)
        logger.info("Saved %s", output_path)

    # Generate data quality documentation.
    _write_quality_report(reports)

    logger.info("All datasets successfully cleaned.")

    return datasets
