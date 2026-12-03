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


# MEMBER 5
