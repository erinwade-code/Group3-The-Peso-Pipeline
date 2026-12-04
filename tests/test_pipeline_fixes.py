# MEMBER 1
"""Regression tests defect & debug fixes across the repository."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from src.acquisition import PROJECT_ROOT, load_events
from src.analysis import (
    add_log_returns,
    linear_trend,
    seasonality_by_month,
    to_monthly,
    yearly_summary,
)
from src.visualization import plot_usdphp_trend


def test_requirements_txt_is_utf8_and_pins_required_packages():
    req_path = PROJECT_ROOT / "requirements.txt"
    raw = req_path.read_bytes()
    assert not raw.startswith((b"\xff\xfe", b"\xfe\xff")), "requirements.txt must not be UTF-16"
    text = raw.decode("utf-8")
    assert "3.14.6" in text

    pkgs = {
        line.split("==")[0].strip().lower()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#") and "==" in line
    }
    for required in ("numpy", "pandas", "scipy", "openpyxl", "matplotlib", "pytest", "nbconvert"):
        assert required in pkgs, f"Missing pinned package: {required}"


def test_known_values_from_scratch_check():
    toy = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]),
            "usd_php": [50.0, 50.0, 100.0],
        }
    )
    out = add_log_returns(toy)
    assert out["log_return"].iloc[1] == 0.0
    assert np.isclose(out["log_return"].iloc[2], np.log(2))

    days = pd.date_range("2024-01-01", periods=12)
    feb = pd.date_range("2024-02-01", periods=12)
    toy2 = pd.DataFrame(
        {"date": days.append(feb), "usd_php": [50.0] * 12 + [51.0] * 12}
    )
    m = to_monthly(toy2)
    assert np.isclose(m["usd_php_avg"].iloc[0], 50.0)
    assert np.isclose(m["pct_change"].iloc[1], 2.0)


def test_plot_usdphp_trend_handles_unsorted_dates(tmp_path):
    dates = pd.date_range("2023-01-01", periods=180, freq="D")
    df = pd.DataFrame({"date": dates, "usd_php": np.linspace(54.0, 57.0, 180)})
    unsorted = df.sample(frac=1.0, random_state=42)

    out_png = tmp_path / "trend.png"
    fig = plot_usdphp_trend(unsorted, save_path=out_png)
    plt.close(fig)
    assert out_png.exists()


def test_analysis_input_guards():
    bad_df = pd.DataFrame({"wrong": [1, 2]})
    with pytest.raises(KeyError):
        yearly_summary(bad_df)
    with pytest.raises(KeyError):
        linear_trend(bad_df)
    with pytest.raises(KeyError):
        seasonality_by_month(bad_df)

    # linear_trend drops NaNs cleanly and guards insufficient dates
    with_nan = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2025-01-01"]),
            "usd_php": [50.0, np.nan, 52.0],
        }
    )
    slope, intercept = linear_trend(with_nan)
    assert np.isfinite(slope) and np.isfinite(intercept)

    one_date = pd.DataFrame(
        {"date": pd.to_datetime(["2024-01-01"]), "usd_php": [50.0]}
    )
    with pytest.raises(ValueError):
        linear_trend(one_date)

    one_month = pd.DataFrame(
        {"month": pd.to_datetime(["2024-01-01"]), "pct_change": [1.2]}
    )
    with pytest.raises(ValueError):
        seasonality_by_month(one_month)


def test_load_events_raises_on_empty_year_range():
    with pytest.raises(ValueError):
        load_events(start_year=1990, end_year=1995)
