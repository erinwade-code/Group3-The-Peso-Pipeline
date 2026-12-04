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
    clean = df[["date", rate_col]].copy()
    clean["date"] = pd.to_datetime(clean["date"])
    clean[rate_col] = pd.to_numeric(clean[rate_col], errors="coerce")
    clean = clean.dropna(subset=["date", rate_col])

    if len(clean) < 2 or clean["date"].nunique() < 2:
        raise ValueError("Need at least two valid observations to fit a linear trend.")

    years = (clean["date"] - clean["date"].min()).dt.days.to_numpy(dtype=float) / 365.25
    slope, intercept = np.polyfit(years, clean[rate_col].to_numpy(dtype=float), 1)
    return float(slope), float(intercept)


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

def rolling_volatility_numpy(log_returns, window=30):
    """Compute 30-day rolling sample standard deviation using NumPy stride tricks."""
    arr = np.asarray(log_returns, dtype=float)
    n = len(arr)
    out = np.full(n, np.nan, dtype=float)
    if n < window:
        return out
    windows = np.lib.stride_tricks.sliding_window_view(arr, window_shape=window)
    out[window - 1:] = np.std(windows, axis=1, ddof=1)
    return out


def event_window_mask_numpy(dates, event_dates, window_days=30):
    """Vectorized NumPy masked event window: True if 0 <= (date - event_date) <= window_days."""
    d_np = np.asarray(dates, dtype="datetime64[D]")
    e_np = np.asarray(event_dates, dtype="datetime64[D]")
    if len(e_np) == 0:
        return np.zeros(len(d_np), dtype=bool)
    diff_days = (d_np[:, None] - e_np[None, :]).astype("timedelta64[D]").astype(np.int64)
    return np.any((diff_days >= 0) & (diff_days <= window_days), axis=1)


def verify_event_window_mask(dates, event_dates, window_days=30):
    """Verify the vectorized NumPy event mask against a simple Python loop."""
    vec_mask = event_window_mask_numpy(dates, event_dates, window_days=window_days)
    ev_list = list(pd.to_datetime(event_dates))
    loop_mask = np.zeros(len(dates), dtype=bool)
    for i, d in enumerate(pd.to_datetime(dates)):
        for ed in ev_list:
            if 0 <= (d - ed).days <= window_days:
                loop_mask[i] = True
                break
    if not np.array_equal(vec_mask, loop_mask):
        raise AssertionError("Vectorized event mask does not match reference Python loop")
    return True


def event_volatility_comparison(daily, events, rate_col="usd_php", window=30, horizon_days=30):
    """Question 3: Compare 30-day rolling USD/PHP volatility in the 30 days after
    geopolitical events against periods without events.
    """
    df = add_log_returns(daily, rate_col=rate_col) if "log_return" not in daily.columns else daily.sort_values("date").reset_index(drop=True).copy()

    vol = np.full(len(df), np.nan, dtype=float)
    vol[1:] = rolling_volatility_numpy(df["log_return"].to_numpy(dtype=float)[1:], window=window)
    df["rolling_vol_30d"] = vol
    df["rolling_vol_30d_pct"] = df["rolling_vol_30d"] * 100.0

    ev = events.copy()
    ev["date"] = pd.to_datetime(ev["date"])
    ev = ev[(ev["date"] >= df["date"].min()) & (ev["date"] <= df["date"].max())].reset_index(drop=True)

    verify_event_window_mask(df["date"], ev["date"], window_days=horizon_days)
    df["post_event_30d"] = event_window_mask_numpy(df["date"], ev["date"], window_days=horizon_days)

    valid = df.dropna(subset=["rolling_vol_30d_pct"]).copy()
    post_ev = valid.loc[valid["post_event_30d"], "rolling_vol_30d_pct"]
    non_ev = valid.loc[~valid["post_event_30d"], "rolling_vol_30d_pct"]

    u_stat, p_val_u = stats.mannwhitneyu(post_ev, non_ev, alternative="two-sided")
    t_stat, p_val_t = stats.ttest_ind(post_ev, non_ev, equal_var=False)

    summary = pd.DataFrame({
        "regime": ["Post-Event (0-30 days)", "Non-Event Periods"],
        "n_days": [len(post_ev), len(non_ev)],
        "mean_pct": [post_ev.mean(), non_ev.mean()],
        "median_pct": [post_ev.median(), non_ev.median()],
        "std_pct": [post_ev.std(ddof=1), non_ev.std(ddof=1)],
        "iqr_pct": [
            post_ev.quantile(0.75) - post_ev.quantile(0.25),
            non_ev.quantile(0.75) - non_ev.quantile(0.25),
        ],
        "min_pct": [post_ev.min(), non_ev.min()],
        "max_pct": [post_ev.max(), non_ev.max()],
    })

    return valid, ev, summary, {
        "mann_whitney_u": float(u_stat),
        "mann_whitney_p": float(p_val_u),
        "welch_t": float(t_stat),
        "welch_p": float(p_val_t),
    }
