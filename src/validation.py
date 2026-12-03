# MEMBER 1
# MEMBER 1
"""Validation: schema checks, custom exceptions, data integrity checks, and logging.

Validates the four loaded datasets in The Peso Pipeline (BSP daily rates,
BSP monthly rates, PSA monthly inflation, and the geopolitical events timeline)
as well as cross-dataset reconciliation between daily and monthly BSP rates.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Domain constants aligned with src/acquisition.py
START_YEAR = 2019
END_YEAR = 2026
USD_PHP_BOUNDS = (20.0, 100.0)
INFLATION_PCT_BOUNDS = (-10.0, 30.0)
SEVERITY_BOUNDS = (1, 10)


# ---------------------------------------------------------------------------
# Logging configuration helper
# ---------------------------------------------------------------------------
def configure_logging(
    level: int = logging.INFO,
    log_file: Optional[Union[str, Path]] = None,
    fmt: str = "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
) -> logging.Logger:
    """Configure root logging for the pipeline without adding duplicate handlers.

    Parameters
    ----------
    level : int
        Logging threshold (default: logging.INFO).
    log_file : str or Path, optional
        Optional file path to also persist log messages in UTF-8.
    fmt : str
        Log record format string.

    Returns
    -------
    logging.Logger
        The validation module logger.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    formatter = logging.Formatter(fmt)

    has_stream = any(
        isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
        for h in root_logger.handlers
    )
    if not has_stream:
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(level)
        stream_handler.setFormatter(formatter)
        root_logger.addHandler(stream_handler)

    if log_file is not None:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        resolved = str(log_path.resolve())
        has_file = any(
            isinstance(h, logging.FileHandler) and getattr(h, "baseFilename", None) == resolved
            for h in root_logger.handlers
        )
        if not has_file:
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)

    logger.info("Logging configured at level %s", logging.getLevelName(level))
    return logger


# ---------------------------------------------------------------------------
# Custom exception hierarchy
# ---------------------------------------------------------------------------
class PipelineValidationError(Exception):
    """Base exception raised when any Peso Pipeline validation rule fails."""


class SchemaValidationError(PipelineValidationError):
    """Raised on empty tables, missing required columns, or incompatible dtypes."""


class ValueRangeError(PipelineValidationError):
    """Raised when numeric or temporal values fall outside expected domain bounds."""


class IntegrityValidationError(PipelineValidationError):
    """Raised on duplicate keys, excess missing values, bad text, or cross-file mismatch."""


# ---------------------------------------------------------------------------
# Generic validation primitives
# ---------------------------------------------------------------------------
def _dtype_matches(series: pd.Series, expected_kind: str) -> bool:
    """Return True if a pandas Series matches a high-level dtype category."""
    if expected_kind == "datetime":
        return bool(pd.api.types.is_datetime64_any_dtype(series))
    if expected_kind == "numeric":
        return bool(pd.api.types.is_numeric_dtype(series)) and not bool(
            pd.api.types.is_bool_dtype(series)
        )
    if expected_kind == "string":
        return bool(
            pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series)
        )
    raise ValueError(f"Unsupported expected dtype category: {expected_kind!r}")


def validate_schema(
    df: pd.DataFrame,
    dataset_name: str,
    required_columns: Sequence[str],
    expected_dtypes: Optional[Mapping[str, str]] = None,
    allow_empty: bool = False,
) -> None:
    """Verify DataFrame type, non-emptiness, required columns, and column dtypes."""
    if not isinstance(df, pd.DataFrame):
        msg = f"{dataset_name}: expected a pandas DataFrame, got {type(df).__name__}"
        logger.error(msg)
        raise SchemaValidationError(msg)

    if not allow_empty and df.empty:
        msg = f"{dataset_name}: DataFrame is empty (0 rows)"
        logger.error(msg)
        raise SchemaValidationError(msg)

    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        msg = (
            f"{dataset_name}: missing required columns {missing_cols}; "
            f"found {list(df.columns)}"
        )
        logger.error(msg)
        raise SchemaValidationError(msg)

    if expected_dtypes:
        for col, expected_kind in expected_dtypes.items():
            if col not in df.columns:
                msg = f"{dataset_name}: cannot check dtype for missing column '{col}'"
                logger.error(msg)
                raise SchemaValidationError(msg)
            if not _dtype_matches(df[col], expected_kind):
                msg = (
                    f"{dataset_name}: column '{col}' expected {expected_kind} dtype, "
                    f"got {df[col].dtype}"
                )
                logger.error(msg)
                raise SchemaValidationError(msg)

    logger.info(
        "[PASS] Schema check for %s (%d rows x %d cols)",
        dataset_name,
        df.shape[0],
        df.shape[1],
    )


def validate_no_duplicates(
    df: pd.DataFrame,
    subset: Sequence[str],
    dataset_name: str,
) -> None:
    """Ensure the specified key column(s) contain no duplicate records."""
    dup_mask = df.duplicated(subset=list(subset), keep=False)
    if dup_mask.any():
        n_extra = int(df.duplicated(subset=list(subset), keep="first").sum())
        sample = df.loc[dup_mask, list(subset)].head(5).to_dict(orient="records")
        msg = (
            f"{dataset_name}: found {n_extra} duplicate record(s) on {list(subset)}. "
            f"Sample: {sample}"
        )
        logger.error(msg)
        raise IntegrityValidationError(msg)

    logger.info("[PASS] Uniqueness check for %s on %s", dataset_name, list(subset))


def validate_missing(
    df: pd.DataFrame,
    max_missing_fraction: Mapping[str, float],
    dataset_name: str,
) -> Dict[str, int]:
    """Verify missing-value fraction per column does not exceed allowed thresholds."""
    missing_counts: Dict[str, int] = {}
    for col, threshold in max_missing_fraction.items():
        if col not in df.columns:
            msg = f"{dataset_name}: column '{col}' not found for missing-value check"
            logger.error(msg)
            raise SchemaValidationError(msg)
        n_null = int(df[col].isna().sum())
        frac = float(df[col].isna().mean()) if len(df) > 0 else 0.0
        missing_counts[col] = n_null
        if frac > threshold:
            msg = (
                f"{dataset_name}: column '{col}' has {n_null} missing values "
                f"({frac:.2%}), exceeding allowed {threshold:.2%}"
            )
            logger.error(msg)
            raise IntegrityValidationError(msg)
        if n_null > 0:
            logger.warning(
                "%s: column '%s' has %d missing value(s) (%.2f%% <= %.2f%% allowed)",
                dataset_name,
                col,
                n_null,
                frac * 100,
                threshold * 100,
            )

    logger.info("[PASS] Missing-value check for %s: %s", dataset_name, missing_counts)
    return missing_counts


def validate_bounds(
    df: pd.DataFrame,
    bounds: Mapping[str, Tuple[Optional[float], Optional[float]]],
    dataset_name: str,
) -> None:
    """Verify non-null numeric values fall within inclusive [low, high] bounds."""
    for col, (low, high) in bounds.items():
        if col not in df.columns:
            msg = f"{dataset_name}: column '{col}' not found for range check"
            logger.error(msg)
            raise SchemaValidationError(msg)
        values = df[col].dropna()
        if values.empty:
            msg = f"{dataset_name}: column '{col}' has no non-null values to range-check"
            logger.error(msg)
            raise ValueRangeError(msg)

        if np.isinf(values.to_numpy(dtype=float)).any():
            msg = f"{dataset_name}: column '{col}' contains infinite values"
            logger.error(msg)
            raise ValueRangeError(msg)

        below = values < low if low is not None else pd.Series(False, index=values.index)
        above = values > high if high is not None else pd.Series(False, index=values.index)
        bad = below | above
        if bad.any():
            msg = (
                f"{dataset_name}: column '{col}' has {int(bad.sum())} value(s) outside "
                f"[{low}, {high}] (observed min={values.min():.4f}, max={values.max():.4f})"
            )
            logger.error(msg)
            raise ValueRangeError(msg)

    logger.info("[PASS] Range check for %s on %s", dataset_name, list(bounds.keys()))


def validate_date_range(
    df: pd.DataFrame,
    date_col: str,
    start_year: int,
    end_year: int,
    dataset_name: str,
    require_month_start: bool = False,
) -> Tuple[str, str]:
    """Verify dates fall within [start_year, end_year] and optionally start on day 1."""
    dates = df[date_col].dropna()
    if dates.empty:
        msg = f"{dataset_name}: column '{date_col}' has no valid dates"
        logger.error(msg)
        raise ValueRangeError(msg)

    years = dates.dt.year
    out_of_range = (years < start_year) | (years > end_year)
    if out_of_range.any():
        msg = (
            f"{dataset_name}: {int(out_of_range.sum())} date(s) outside "
            f"{start_year}-{end_year} (min={dates.min().date()}, max={dates.max().date()})"
        )
        logger.error(msg)
        raise ValueRangeError(msg)

    if require_month_start and not (dates.dt.day == 1).all():
        bad_days = int((dates.dt.day != 1).sum())
        msg = (
            f"{dataset_name}: {bad_days} row(s) in '{date_col}' are not aligned to "
            f"day 1 of the month"
        )
        logger.error(msg)
        raise IntegrityValidationError(msg)

    dmin, dmax = str(dates.min().date()), str(dates.max().date())
    logger.info("[PASS] Date range check for %s: %s to %s", dataset_name, dmin, dmax)
    return dmin, dmax


def validate_non_empty_strings(
    df: pd.DataFrame,
    cols: Iterable[str],
    dataset_name: str,
) -> None:
    """Verify text columns contain no empty or whitespace-only entries."""
    cols = list(cols)
    for col in cols:
        if col not in df.columns:
            msg = f"{dataset_name}: column '{col}' not found for text check"
            logger.error(msg)
            raise SchemaValidationError(msg)
        stripped = df[col].dropna().astype(str).str.strip()
        blank_count = int((stripped == "").sum())
        if blank_count > 0:
            msg = f"{dataset_name}: column '{col}' has {blank_count} blank text value(s)"
            logger.error(msg)
            raise IntegrityValidationError(msg)

    logger.info("[PASS] Non-empty string check for %s on %s", dataset_name, cols)


# ---------------------------------------------------------------------------
# Dataset-specific validators
# ---------------------------------------------------------------------------
def validate_bsp_daily(
    df: pd.DataFrame,
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
) -> Dict[str, Any]:
    """Validate the loaded BSP daily USD/PHP table (date, usd_php)."""
    name = "bsp_usdphp_daily"
    validate_schema(
        df,
        dataset_name=name,
        required_columns=["date", "usd_php"],
        expected_dtypes={"date": "datetime", "usd_php": "numeric"},
    )
    missing = validate_missing(df, {"date": 0.0, "usd_php": 0.0}, name)
    validate_no_duplicates(df, ["date"], name)
    dmin, dmax = validate_date_range(df, "date", start_year, end_year, name)
    validate_bounds(df, {"usd_php": USD_PHP_BOUNDS}, name)

    return {
        "dataset": name,
        "status": "PASS",
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "missing_cells": int(sum(missing.values())),
        "date_min": dmin,
        "date_max": dmax,
        "notes": f"usd_php range: {df['usd_php'].min():.3f} to {df['usd_php'].max():.3f}",
    }


def validate_bsp_monthly(
    df: pd.DataFrame,
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
    max_missing_fraction: float = 0.05,
) -> Dict[str, Any]:
    """Validate the loaded BSP monthly USD/PHP table (month, avg_rate, eop_rate)."""
    name = "bsp_usdphp_monthly"
    validate_schema(
        df,
        dataset_name=name,
        required_columns=["month", "avg_rate", "eop_rate"],
        expected_dtypes={
            "month": "datetime",
            "avg_rate": "numeric",
            "eop_rate": "numeric",
        },
    )
    missing = validate_missing(
        df,
        {
            "month": 0.0,
            "avg_rate": max_missing_fraction,
            "eop_rate": max_missing_fraction,
        },
        name,
    )
    validate_no_duplicates(df, ["month"], name)
    dmin, dmax = validate_date_range(
        df, "month", start_year, end_year, name, require_month_start=True
    )
    validate_bounds(
        df,
        {"avg_rate": USD_PHP_BOUNDS, "eop_rate": USD_PHP_BOUNDS},
        name,
    )

    return {
        "dataset": name,
        "status": "PASS",
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "missing_cells": int(sum(missing.values())),
        "date_min": dmin,
        "date_max": dmax,
        "notes": f"Unpublished trailing months: {missing['avg_rate']} avg_rate NaN",
    }


def validate_inflation(
    df: pd.DataFrame,
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
    max_missing_fraction: float = 0.05,
) -> Dict[str, Any]:
    """Validate the loaded PSA monthly headline inflation table (month, inflation_pct)."""
    name = "psa_inflation_monthly"
    validate_schema(
        df,
        dataset_name=name,
        required_columns=["month", "inflation_pct"],
        expected_dtypes={"month": "datetime", "inflation_pct": "numeric"},
    )
    missing = validate_missing(
        df, {"month": 0.0, "inflation_pct": max_missing_fraction}, name
    )
    validate_no_duplicates(df, ["month"], name)
    dmin, dmax = validate_date_range(
        df, "month", start_year, end_year, name, require_month_start=True
    )
    validate_bounds(df, {"inflation_pct": INFLATION_PCT_BOUNDS}, name)

    return {
        "dataset": name,
        "status": "PASS",
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "missing_cells": int(sum(missing.values())),
        "date_min": dmin,
        "date_max": dmax,
        "notes": (
            f"inflation_pct range: {df['inflation_pct'].min():.1f}% to "
            f"{df['inflation_pct'].max():.1f}% ({missing['inflation_pct']} trailing NaN)"
        ),
    }


def validate_events(
    df: pd.DataFrame,
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
) -> Dict[str, Any]:
    """Validate the loaded geopolitical events timeline table."""
    name = "geopolitical_events_timeline"
    validate_schema(
        df,
        dataset_name=name,
        required_columns=[
            "date",
            "event_type",
            "event_description",
            "event_severity",
        ],
        expected_dtypes={
            "date": "datetime",
            "event_type": "string",
            "event_description": "string",
            "event_severity": "numeric",
        },
    )
    missing = validate_missing(
        df,
        {
            "date": 0.0,
            "event_type": 0.0,
            "event_description": 0.0,
            "event_severity": 0.0,
        },
        name,
    )
    validate_non_empty_strings(df, ["event_type", "event_description"], name)
    validate_no_duplicates(df, ["date", "event_description"], name)
    dmin, dmax = validate_date_range(df, "date", start_year, end_year, name)
    validate_bounds(df, {"event_severity": SEVERITY_BOUNDS}, name)

    # Ensure severities are whole numbers (1..10 scale)
    sev = df["event_severity"].to_numpy(dtype=float)
    if not np.all(np.isclose(sev, np.round(sev))):
        msg = f"{name}: event_severity must contain integer scores on a 1-10 scale"
        logger.error(msg)
        raise ValueRangeError(msg)

    return {
        "dataset": name,
        "status": "PASS",
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "missing_cells": int(sum(missing.values())),
        "date_min": dmin,
        "date_max": dmax,
        "notes": (
            f"{df['event_type'].nunique()} event types; "
            f"severity {int(df['event_severity'].min())}-{int(df['event_severity'].max())}"
        ),
    }


def validate_daily_vs_monthly(
    daily_df: pd.DataFrame,
    monthly_bsp_df: pd.DataFrame,
    min_obs: int = 10,
    tol: float = 1e-3,
) -> Dict[str, Any]:
    """Cross-check daily BSP monthly averages against the official BSP monthly file."""
    name = "reconciliation_daily_vs_monthly"
    grouped = daily_df.groupby(daily_df["date"].dt.to_period("M"))["usd_php"]
    calc = pd.DataFrame({"calc_avg": grouped.mean(), "n_obs": grouped.size()})
    calc = calc[calc["n_obs"] >= min_obs].copy()
    calc.index = calc.index.to_timestamp()
    calc = calc.rename_axis("month").reset_index()

    ref = monthly_bsp_df[["month", "avg_rate"]].dropna(subset=["avg_rate"])
    merged = calc.merge(ref, on="month", how="inner")
    if merged.empty:
        msg = f"{name}: no overlapping months between daily and monthly BSP datasets"
        logger.error(msg)
        raise IntegrityValidationError(msg)

    merged["abs_diff"] = (merged["calc_avg"] - merged["avg_rate"]).abs()
    max_diff = float(merged["abs_diff"].max())
    if max_diff > tol:
        worst = merged.loc[merged["abs_diff"].idxmax()]
        msg = (
            f"{name}: daily average diverges from BSP monthly avg_rate by "
            f"{max_diff:.6f} PHP in {worst['month'].strftime('%Y-%m')} (tolerance={tol})"
        )
        logger.error(msg)
        raise IntegrityValidationError(msg)

    logger.info(
        "[PASS] Reconciliation: %d overlapping months matched within %.2e PHP (tol=%.4f)",
        len(merged),
        max_diff,
        tol,
    )
    return {
        "dataset": name,
        "status": "PASS",
        "rows": int(len(merged)),
        "columns": 2,
        "missing_cells": 0,
        "date_min": str(merged["month"].min().date()),
        "date_max": str(merged["month"].max().date()),
        "notes": f"Max abs diff across {len(merged)} months = {max_diff:.2e} PHP",
    }


def validate_all(
    daily_df: pd.DataFrame,
    monthly_bsp_df: pd.DataFrame,
    inflation_df: pd.DataFrame,
    events_df: pd.DataFrame,
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
) -> pd.DataFrame:
    """Run all dataset validators and cross-file reconciliation; return summary table."""
    results = [
        validate_bsp_daily(daily_df, start_year=start_year, end_year=end_year),
        validate_bsp_monthly(monthly_bsp_df, start_year=start_year, end_year=end_year),
        validate_inflation(inflation_df, start_year=start_year, end_year=end_year),
        validate_events(events_df, start_year=start_year, end_year=end_year),
        validate_daily_vs_monthly(daily_df, monthly_bsp_df),
    ]
    report = pd.DataFrame(results)
    logger.info("All %d validation checks passed.", len(results))
    return report
