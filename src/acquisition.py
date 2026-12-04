# MEMBER 2

"""Acquisition: load raw files, reshape the BSP/PSA layouts, check columns and types.
"""
import hashlib
import logging
import numbers
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xls"}

START_YEAR = 2019
END_YEAR = 2026
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_FULL = ["January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December"]


def file_fingerprint(path):
    """Return (size_in_bytes, sha256_hex) so the exact input version is recorded."""
    path = Path(path)
    return path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()


def _check_path(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Raw file not found: {path}")
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Unsupported file type '{path.suffix}'. "
                         f"Use one of {sorted(SUPPORTED_SUFFIXES)}")
    return path


def _read_any(path, **read_kwargs):
    path = _check_path(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, **read_kwargs)
    return pd.read_excel(path, **read_kwargs)


def load_raw_file(path, required_columns, **read_kwargs):
    """Load a tidy CSV/Excel file as-is and check required columns exist.

    Raises FileNotFoundError, or ValueError (unsupported type, empty, missing columns).
    """
    path = Path(path)
    df = _read_any(path, **read_kwargs)
    if df.empty:
        raise ValueError(f"{path.name} loaded but contains no rows")
    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name} is missing required columns {missing}. "
                         f"Found: {list(df.columns)}")
    size, sha = file_fingerprint(path)
    logger.info("Loaded %s: %d rows x %d cols, %d bytes, sha256=%s",
                path.name, df.shape[0], df.shape[1], size, sha[:12])
    return df


def check_column_types(df, expected, max_bad_fraction=0.05):
    """Check columns can be read as 'numeric' or 'date'. Does not modify df.

    Raises ValueError if a column is missing, empty, or more than
    max_bad_fraction of its non-missing values cannot be converted.
    """
    converters = {
        "numeric": lambda s: pd.to_numeric(s, errors="coerce"),
        "date": lambda s: pd.to_datetime(s, errors="coerce"),
    }
    for col, kind in expected.items():
        if col not in df.columns:
            raise ValueError(f"Column '{col}' not found for type check")
        if kind not in converters:
            raise ValueError(f"Unknown type check '{kind}' for column '{col}'")
        values = df[col].dropna()
        if values.empty:
            raise ValueError(f"Column '{col}' has no values")
        bad = converters[kind](values).isna().mean()
        if bad > max_bad_fraction:
            raise ValueError(f"Column '{col}': {bad:.1%} of values are not valid {kind} values")
        logger.info("Type check passed for '%s' as %s (%.1f%% unconvertible)",
                    col, kind, bad * 100)


# ---------------------------------------------------------------------------
# BSP daily: stacked year blocks, each a Day (1-31) x Month (Jan-Dec) grid.
# Missing days are marked '..', '...' or the ellipsis character.
# ---------------------------------------------------------------------------
def load_bsp_daily(path=RAW_DIR / "bsp_usdphp_daily.xlsx",
                   start_year=START_YEAR, end_year=END_YEAR):
    """Reshape the BSP daily grid into a long table: date, usd_php (raw values).

    Rows are returned exactly one per grid cell that has a value; markers for
    'no rate' ('..', '...', '…') become NaN and are dropped. No other cleaning.
    """
    path = _check_path(path)
    grid = pd.read_excel(path, header=None)
    if grid.shape[1] < 13:
        raise ValueError(f"{path.name}: expected at least 13 columns (Day + 12 months), "
                         f"found {grid.shape[1]}")

    records, year, header_ok = [], None, False
    for _, row in grid.iterrows():
        first = row.iloc[0]
        # year header row: a 4-digit number with nothing else on the row
        if (isinstance(first, numbers.Real) and not pd.isna(first)
                and 1900 < first < 2100 and row.iloc[1:13].isna().all()):
            year, header_ok = int(first), False
            continue
        if first == "Day":
            header_ok = [str(v).strip() for v in row.iloc[1:13]] == MONTH_ABBR
            if not header_ok:
                raise ValueError(f"{path.name}: unexpected month header in year {year}")
            continue
        if (year is None or not header_ok or not isinstance(first, numbers.Real)
                or pd.isna(first) or not 1 <= first <= 31):
            continue
        if not start_year <= year <= end_year:
            continue
        for m in range(12):
            val = pd.to_numeric(row.iloc[m + 1], errors="coerce")  # '..' -> NaN
            if pd.isna(val):
                continue
            try:
                date = pd.Timestamp(year=year, month=m + 1, day=int(first))
            except ValueError:      # e.g. Feb 30 cells in the grid
                continue
            records.append((date, float(val)))

    df = pd.DataFrame(records, columns=["date", "usd_php"])
    if df.empty:
        raise ValueError(f"{path.name}: no rates found for {start_year}-{end_year}")
    check_column_types(df, {"date": "date", "usd_php": "numeric"})
    size, sha = file_fingerprint(path)
    logger.info("Parsed %s: %d daily rates %s to %s, sha256=%s", path.name, len(df),
                df["date"].min().date(), df["date"].max().date(), sha[:12])
    return df.sort_values("date").reset_index(drop=True)


# ---------------------------------------------------------------------------
# BSP monthly: columns [blank, Period(year), month name, Average, End-of-Period]
# The year appears only on the first row of each year (forward-fill it).
# ---------------------------------------------------------------------------
def load_bsp_monthly(path=RAW_DIR / "bsp_usdphp_monthly.xlsx",
                     start_year=START_YEAR, end_year=END_YEAR):
    """Return month, avg_rate, eop_rate from the BSP monthly file (used for validation)."""
    path = _check_path(path)
    raw = pd.read_excel(path, header=None)
    df = raw.iloc[:, 1:5].copy()
    df.columns = ["year", "month_name", "avg_rate", "eop_rate"]
    df["year"] = pd.to_numeric(df["year"], errors="coerce").ffill()
    df["month_name"] = df["month_name"].astype(str).str.strip()
    df = df[df["month_name"].isin(MONTH_FULL)].copy()
    df["month"] = pd.to_datetime(
        df["year"].astype(int).astype(str) + "-"
        + (df["month_name"].map(MONTH_FULL.index) + 1).astype(str) + "-01")
    for c in ("avg_rate", "eop_rate"):
        df[c] = pd.to_numeric(df[c], errors="coerce")   # 'n.a.' -> NaN
    df = df[(df["month"].dt.year >= start_year) & (df["month"].dt.year <= end_year)]
    if df.empty:
        raise ValueError(f"{path.name}: no monthly rows for {start_year}-{end_year}")
    check_column_types(df, {"avg_rate": "numeric"})
    logger.info("Parsed %s: %d months", path.name, len(df))
    return df[["month", "avg_rate", "eop_rate"]].reset_index(drop=True)


# ---------------------------------------------------------------------------
# PSA inflation: wide table. Row 2 holds years, row 3 holds Jan..Dec + 'Ave',
# row 4 is the 'ALL ITEMS' row for the Philippines.
# ---------------------------------------------------------------------------
def load_inflation(path=RAW_DIR / "psa_inflation_monthly.xlsx",
                   start_year=START_YEAR, end_year=END_YEAR):
    """Return month, inflation_pct (year-on-year CPI change, all items)."""
    path = _check_path(path)
    raw = pd.read_excel(path, header=None)
    if raw.shape[0] < 5:
        raise ValueError(f"{path.name}: too few rows")
    years = raw.iloc[2].ffill()
    labels = raw.iloc[3]
    values = raw.iloc[4]
    if "ALL ITEMS" not in str(raw.iloc[4, 1]).upper():
        raise ValueError(f"{path.name}: row 5 is not the ALL ITEMS row: {raw.iloc[4, 1]!r}")

    records = []
    for col in range(2, raw.shape[1]):
        label = str(labels.iloc[col]).strip()
        if label not in MONTH_ABBR:          # skips the yearly 'Ave' columns
            continue
        year = int(float(years.iloc[col]))
        if not start_year <= year <= end_year:
            continue
        month = pd.Timestamp(year=year, month=MONTH_ABBR.index(label) + 1, day=1)
        records.append((month, pd.to_numeric(values.iloc[col], errors="coerce")))

    df = pd.DataFrame(records, columns=["month", "inflation_pct"])
    if df.empty:
        raise ValueError(f"{path.name}: no inflation values found")
    check_column_types(df, {"month": "date", "inflation_pct": "numeric"})
    logger.info("Parsed %s: %d months (%d missing)", path.name, len(df),
                df["inflation_pct"].isna().sum())
    return df.reset_index(drop=True)


def load_events(path=RAW_DIR / "geopolitical_events_timeline.csv",
                start_year=START_YEAR, end_year=END_YEAR):
    """Load the events CSV, restricted to start_year..end_year."""
    if start_year > end_year:
        raise ValueError(f"Invalid year range: {start_year}..{end_year}")
    df = load_raw_file(path, ["date", "event_type", "event_description", "event_severity"])
    check_column_types(df, {"date": "date", "event_severity": "numeric"})
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df[(df["date"].dt.year >= start_year) & (df["date"].dt.year <= end_year)]
    if df.empty:
        raise ValueError(f"No events found for year range {start_year}..{end_year}")
    return df.sort_values("date").reset_index(drop=True)
