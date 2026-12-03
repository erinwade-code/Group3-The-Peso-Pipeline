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


# MEMBER 5