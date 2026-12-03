# MEMBER 2
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _save(fig, save_path):
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")


def plot_usdphp_trend(daily, rate_col="usd_php", save_path=None):
    """Line chart of the daily USD/PHP rate with a 365-day rolling average."""
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(daily["date"], daily[rate_col], color="lightsteelblue", linewidth=0.8,
            label="Daily BSP reference rate")
    smooth = daily.set_index("date")[rate_col].rolling("365D", min_periods=100).mean()
    ax.plot(smooth.index, smooth.values, color="navy", linewidth=2, label="365-day rolling average")
    ax.set_title(f"USD/PHP reference rate, {daily['date'].min().year}-{daily['date'].max().year}")
    ax.set_xlabel("Year")
    ax.set_ylabel("PHP per 1 USD (higher = weaker peso)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    _save(fig, save_path)
    return fig


def plot_seasonality(summary, save_path=None):
    """Bar chart of average month-over-month % change by calendar month."""
    fig, ax = plt.subplots(figsize=(9, 5))
    sem = summary["std"] / np.sqrt(summary["count"])
    ax.bar(summary.index, summary["mean"], yerr=sem, capsize=3, color="steelblue")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTH_LABELS)
    ax.set_title("Average monthly change in USD/PHP by calendar month")
    ax.set_xlabel("Calendar month")
    ax.set_ylabel("Mean month-over-month change (%)")
    ax.text(0.99, 0.02, "Error bars: ±1 standard error", transform=ax.transAxes,
            ha="right", fontsize=8)
    fig.tight_layout()
    _save(fig, save_path)
    return fig




# MEMBER 4
# Ensure these imports exist at top of file (skip any already present):
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from src.acquisition import PROJECT_ROOT

Q2_FIG_DIR = PROJECT_ROOT / "reports" / "figures"


def _q2_save(fig, name):
    Q2_FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(Q2_FIG_DIR / name, dpi=150, bbox_inches="tight")


def plot_q2_lag_correlation(table, peak_lag, alpha=0.05, save_as="q2_lag_correlation.png"):
    """Pearson r by lag 0-6: peak outlined red, significant (p<alpha) bars blue, others gray."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = ["tab:blue" if p < alpha else "lightgray" for p in table["pearson_p"].fillna(1)]
    bars = ax.bar(table["lag"], table["pearson_r"], color=colors)
    pk = table.index[table["lag"] == peak_lag][0]
    bars[pk].set_edgecolor("red")
    bars[pk].set_linewidth(2.5)
    ax.plot(table["lag"], table["spearman_rho"], "k--o", ms=4, lw=1, label="Spearman rho")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(table["lag"])
    ax.set_xlabel("Lag k (months): peso change at t vs inflation at t + k")
    ax.set_ylabel("Correlation coefficient")
    ax.set_title(f"USD/PHP monthly % change vs inflation: correlation by lag "
                 f"(peak = {peak_lag} mo)")
    handles = [plt.Rectangle((0, 0), 1, 1, color="tab:blue", label=f"Pearson r, p < {alpha}"),
               plt.Rectangle((0, 0), 1, 1, color="lightgray", label=f"Pearson r, p >= {alpha}"),
               plt.Rectangle((0, 0), 1, 1, fill=False, edgecolor="red", lw=2.5, label="Peak lag")]
    ax.legend(handles=handles + ax.get_lines()[:1], loc="best", fontsize=8)
    _q2_save(fig, save_as)
    return fig, ax


def plot_q2_peso_vs_inflation(df, lag, x="avg_pct_change", y="inflation_pct",
                              save_as="q2_peso_vs_inflation.png"):
    """Scatter + OLS line: peso % change at t vs inflation (%) at t + lag."""
    pair = pd.DataFrame({"x": df[x], "y": df[y].shift(-lag)}).dropna()
    if len(pair) < 3:
        raise ValueError(f"Too few valid pairs ({len(pair)}) for lag {lag}")
    slope, intercept = np.polyfit(pair["x"], pair["y"], 1)
    xs = np.linspace(pair["x"].min(), pair["x"].max(), 100)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(pair["x"], pair["y"], alpha=0.7, label=f"Months (n={len(pair)})")
    ax.plot(xs, slope * xs + intercept, "r-", label=f"OLS fit (slope={slope:.2f})")
    ax.axhline(0, color="gray", lw=0.6)
    ax.axvline(0, color="gray", lw=0.6)
    ax.xaxis.set_major_formatter(PercentFormatter(decimals=1))
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=1))
    ax.set_xlabel("Monthly USD/PHP avg-rate change at t (%)")
    ax.set_ylabel(f"Inflation at t + {lag} (% YoY)")
    ax.set_title(f"Peso change vs inflation at strongest lag ({lag} mo), 2019 - 2026")
    ax.legend()
    _q2_save(fig, save_as)
    return fig, ax

# MEMBER 5