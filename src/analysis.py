# MEMBER 2
import numpy as np
import pandas as pd
from scipy import stats


def add_log_returns(df, rate_col="usd_php"):
    """Return a date-sorted copy of df with a 'log_return' column.

    log_return = ln(rate_t) - ln(rate_{t-1}), computed between consecutive
    observed (business) days. Raises KeyError if a column is missing and
    ValueError if any rate is not positive.
    """
    for col in ("date", rate_col):
        if col not in df.columns:
            raise KeyError(f"Missing required column '{col}'")
    out = df.sort_values("date").reset_index(drop=True)
    if (out[rate_col] <= 0).any():
        raise ValueError("Rates must be positive to compute log returns")
    out["log_return"] = np.log(out[rate_col].to_numpy(dtype=float))
    out["log_return"] = out["log_return"].diff()
    return out


def to_monthly(df, rate_col="usd_php", min_obs=10):
    """Aggregate daily rates to monthly averages with month-over-month % change.

    Months with fewer than min_obs daily observations (e.g. a partial current
    month) are dropped so they do not distort the monthly change.
    Returns columns: month (month start), usd_php_avg, n_obs, pct_change.
    """
    for col in ("date", rate_col):
        if col not in df.columns:
            raise KeyError(f"Missing required column '{col}'")
    grouped = df.groupby(df["date"].dt.to_period("M"))[rate_col]
    monthly = pd.DataFrame({"usd_php_avg": grouped.mean(), "n_obs": grouped.size()})
    monthly = monthly[monthly["n_obs"] >= min_obs].copy()
    monthly["pct_change"] = monthly["usd_php_avg"].pct_change() * 100
    monthly.index = monthly.index.to_timestamp()
    return monthly.rename_axis("month").reset_index()


def yearly_summary(df, rate_col="usd_php"):
    """Mean, min and max of the rate for each calendar year."""
    return df.assign(year=df["date"].dt.year).groupby("year")[rate_col].agg(["mean", "min", "max"])


def linear_trend(df, rate_col="usd_php"):
    """Fit a straight line to the rate over time.

    Returns (slope_php_per_year, intercept). Positive slope = weaker peso.
    """
    years = (df["date"] - df["date"].min()).dt.days.to_numpy() / 365.25
    slope, intercept = np.polyfit(years, df[rate_col].to_numpy(dtype=float), 1)
    return slope, intercept


def seasonality_by_month(monthly):
    """Average month-over-month % change per calendar month, plus a Kruskal-Wallis test.

    Returns (summary_dataframe, {"H": ..., "p_value": ..., "n_months": ...}).
    With 2019-2026 there are only about 8 observations per calendar month,
    so the test has low power; report it as exploratory.
    """
    d = monthly.dropna(subset=["pct_change"]).copy()
    d["cal_month"] = d["month"].dt.month
    summary = d.groupby("cal_month")["pct_change"].agg(["mean", "std", "count"])
    groups = [g["pct_change"].to_numpy() for _, g in d.groupby("cal_month")]
    h_stat, p_value = stats.kruskal(*groups)
    return summary, {"H": float(h_stat), "p_value": float(p_value), "n_months": len(d)}



# MEMBER 4
# Ensure these imports exist at top of file (skip any already present):
import numpy as np
import pandas as pd
from scipy import stats

import logging
logger = logging.getLogger(__name__)

from src.acquisition import PROJECT_ROOT, check_column_types, load_raw_file

Q2_PROCESSED = PROJECT_ROOT / "data" / "processed" / "integrated_monthly.csv"
Q2_COLS = ["month", "avg_rate", "eop_rate", "inflation_pct"]


# ---------------------------------------------------------------- Question 2
def q2_load_monthly(path=Q2_PROCESSED, expected_rows=96):
    """Load integrated monthly data; log row count and inflation NaN count."""
    df = load_raw_file(path, Q2_COLS, parse_dates=["month"])
    check_column_types(df, {"month": "date", "avg_rate": "numeric",
                            "eop_rate": "numeric", "inflation_pct": "numeric"})
    df = df.sort_values("month").reset_index(drop=True)
    if df["month"].duplicated().any():
        raise ValueError("Duplicate months in integrated_monthly.csv")
    logger.info("Q2 rows=%d, inflation_pct NaN=%d", len(df), df["inflation_pct"].isna().sum())
    if len(df) != expected_rows:
        logger.warning("Q2 expected %d rows, found %d", expected_rows, len(df))
    return df


def q2_add_changes(df):
    """Add avg_pct_change = avg_rate.pct_change() * 100."""
    out = df.copy()
    out["avg_pct_change"] = out["avg_rate"].pct_change() * 100
    return out


def q2_lag_table(df, x="avg_pct_change", y="inflation_pct", max_lag=6):
    """Pearson/Spearman of peso change at t vs inflation at t+k, NaNs dropped pairwise.

    Returns: lag, n_obs, pearson_r, pearson_p, spearman_rho, spearman_p.
    """
    missing = [c for c in (x, y) if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns {missing}; run q2_add_changes first")
    rows = []
    for k in range(max_lag + 1):
        pair = pd.concat([df[x], df[y].shift(-k)], axis=1).dropna()
        a, b = pair.iloc[:, 0], pair.iloc[:, 1]
        if len(pair) < 3 or a.nunique() < 2 or b.nunique() < 2:
            logger.warning("Q2 lag %d: insufficient valid pairs (n=%d)", k, len(pair))
            rows.append((k, len(pair), *[np.nan] * 4))
            continue
        pr, pp = stats.pearsonr(a, b)
        sr, sp = stats.spearmanr(a, b)
        rows.append((k, len(pair), pr, pp, sr, sp))
    return pd.DataFrame(rows, columns=["lag", "n_obs", "pearson_r", "pearson_p",
                                       "spearman_rho", "spearman_p"])


def q2_strongest_lag(table, col="pearson_r"):
    """Lag with largest |col| (default Pearson r)."""
    valid = table.dropna(subset=[col])
    if valid.empty:
        raise ValueError("No valid correlations to rank")
    return int(valid.loc[valid[col].abs().idxmax(), "lag"])


def run_question2(path=Q2_PROCESSED):
    """Q2 pipeline -> (df_with_changes, lag_table, peak_lag). Prints table and peak."""
    df = q2_add_changes(q2_load_monthly(path))
    table = q2_lag_table(df)
    peak = q2_strongest_lag(table)
    peak_sp = q2_strongest_lag(table, "spearman_rho")
    row = table.loc[table["lag"] == peak].iloc[0]
    print(table.round(4).to_string(index=False))
    print(f"\nStrongest lag (|Pearson r|): {peak} mo | r={row['pearson_r']:.3f}, "
          f"p={row['pearson_p']:.4f}, n={int(row['n_obs'])}")
    print(f"Strongest lag (|Spearman rho|): {peak_sp} mo")
    logger.info("Q2 peak lag pearson=%d spearman=%d", peak, peak_sp)
    return df, table, peak


# MEMBER 5
