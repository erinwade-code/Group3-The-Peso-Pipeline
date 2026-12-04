# MEMBER 5
"""Benchmarking module: pure-Python loops vs. vectorized NumPy operations."""
import time
import numpy as np
import pandas as pd

from src.acquisition import load_bsp_daily, load_events
from src.analysis import (
    add_log_returns,
    rolling_volatility_numpy,
    event_window_mask_numpy,
)


def loop_rolling_volatility(log_returns, window=30):
    """Pure-Python sliding window loop for sample standard deviation."""
    n = len(log_returns)
    out = np.full(n, np.nan, dtype=float)
    for i in range(window - 1, n):
        window_slice = log_returns[i - window + 1 : i + 1]
        if np.any(np.isnan(window_slice)):
            continue
        mean_val = sum(window_slice) / window
        var_val = sum((x - mean_val) ** 2 for x in window_slice) / (window - 1)
        out[i] = var_val ** 0.5
    return out


def loop_event_mask(dates_int, event_dates_int, window_days=30):
    """Nested Python loop checking whether each date falls within [0, window_days] of any event."""
    n = len(dates_int)
    mask = np.zeros(n, dtype=bool)
    for i in range(n):
        d = dates_int[i]
        for ed in event_dates_int:
            if 0 <= (d - ed) <= window_days:
                mask[i] = True
                break
    return mask


def _time_callable(fn, *args, repeats=10):
    """Return average runtime in milliseconds over `repeats` runs."""
    start = time.perf_counter()
    for _ in range(repeats):
        fn(*args)
    return ((time.perf_counter() - start) / repeats) * 1000.0


def run_benchmarks(daily, events, repeats=10):
    """Compare loop vs. vectorized NumPy on actual dataset size and 25x scaled size."""
    df = add_log_returns(daily) if "log_return" not in daily.columns else daily.copy()
    returns = df["log_return"].dropna().to_numpy(dtype=float)

    ev = events.copy()
    ev["date"] = pd.to_datetime(ev["date"])
    ev = ev[(ev["date"] >= df["date"].min()) & (ev["date"] <= df["date"].max())]
    event_dates_int = ev["date"].values.astype("datetime64[D]").astype(np.int64)

    rows = []
    for label, mult in [("Actual dataset (N=1,934)", 1), ("Scaled 25x (N=48,350)", 25)]:
        r_arr = np.tile(returns, mult)
        d_arr = np.arange(len(r_arr), dtype=np.int64)
        e_arr = np.linspace(0, len(r_arr), len(event_dates_int) * mult, dtype=np.int64)

        t_loop_vol = _time_callable(loop_rolling_volatility, r_arr, 30, repeats=repeats)
        t_vec_vol = _time_callable(rolling_volatility_numpy, r_arr, 30, repeats=repeats)

        t_loop_mask = _time_callable(loop_event_mask, d_arr, e_arr, 30, repeats=repeats)
        t_vec_mask = _time_callable(
            event_window_mask_numpy,
            d_arr.astype("datetime64[D]"),
            e_arr.astype("datetime64[D]"),
            30,
            repeats=repeats,
        )

        rows.append({
            "dataset_scale": label,
            "n_rows": len(r_arr),
            "n_events": len(e_arr),
            "vol_loop_ms": round(t_loop_vol, 3),
            "vol_numpy_ms": round(t_vec_vol, 3),
            "vol_speedup": f"{t_loop_vol / t_vec_vol:.1f}x",
            "mask_loop_ms": round(t_loop_mask, 3),
            "mask_numpy_ms": round(t_vec_mask, 3),
            "mask_speedup": f"{t_loop_mask / t_vec_mask:.1f}x",
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    daily_df = load_bsp_daily()
    events_df = load_events()
    print(run_benchmarks(daily_df, events_df).to_string(index=False))
