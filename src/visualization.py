# MEMBER 2
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd 

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _save(fig, save_path):
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")


def plot_usdphp_trend(daily, rate_col="usd_php", save_path=None):
    """Line chart of the daily USD/PHP rate with a 365-day rolling average."""
    df = daily.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["date"], df[rate_col], color="lightsteelblue", linewidth=0.8,
            label="Daily BSP reference rate")
    smooth = df.set_index("date")[rate_col].rolling("365D", min_periods=100).mean()
    ax.plot(smooth.index, smooth.values, color="navy", linewidth=2, label="365-day rolling average")
    ax.set_title(f"USD/PHP reference rate, {df['date'].min().year}-{df['date'].max().year}")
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
    ax.text(0.99, 0.02, "Error bars: Â±1 standard error", transform=ax.transAxes,
            ha="right", fontsize=8)
    fig.tight_layout()
    _save(fig, save_path)
    return fig




# MEMBER 4


# MEMBER 5
def plot_volatility_timeline(valid_df, events_df, window_days=30, save_path=None):
    """Line chart of 30-day rolling USD/PHP volatility with shaded 30-day post-event windows."""
    import pandas as pd

    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(valid_df["date"], valid_df["rolling_vol_30d_pct"], color="#1b365d",
            linewidth=1.2, label="30-day rolling volatility (%)")

    for i, row in events_df.iterrows():
        start_dt = pd.to_datetime(row["date"])
        end_dt = start_dt + pd.Timedelta(days=window_days)
        ax.axvspan(start_dt, end_dt, color="#d9534f", alpha=0.18,
                   label=f"{window_days}-day post-event window" if i == 0 else "")

    non_ev_mean = valid_df.loc[~valid_df["post_event_30d"], "rolling_vol_30d_pct"].mean()
    ax.axhline(non_ev_mean, color="#4a5568", linestyle="--", linewidth=1.0,
               label=f"Non-event mean ({non_ev_mean:.3f}%)")

    ax.set_title("USD/PHP 30-Day Rolling Volatility and Geopolitical Event Windows (2019-2026)")
    ax.set_xlabel("Year")
    ax.set_ylabel("30-day rolling std of daily log returns (%)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    _save(fig, save_path)
    return fig


def plot_volatility_comparison(valid_df, save_path=None):
    """Boxplot comparing 30-day rolling volatility between non-event and post-event windows."""
    non_ev = valid_df.loc[~valid_df["post_event_30d"], "rolling_vol_30d_pct"].to_numpy()
    post_ev = valid_df.loc[valid_df["post_event_30d"], "rolling_vol_30d_pct"].to_numpy()

    fig, ax = plt.subplots(figsize=(7, 4.5))
    bp = ax.boxplot(
        [non_ev, post_ev],
        tick_labels=[
            f"Non-Event Periods\n(n = {len(non_ev)})",
            f"30-Day Post-Event Windows\n(n = {len(post_ev)})",
        ],
        patch_artist=True,
        widths=0.45,
        medianprops=dict(color="#111111", linewidth=1.8),
    )
    for patch, color in zip(bp["boxes"], ["#5c7cfa", "#e03131"]):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)

    ax.scatter([1, 2], [non_ev.mean(), post_ev.mean()], color="gold", edgecolor="black",
               zorder=5, s=60, marker="D", label="Group Mean")
    ax.set_title("USD/PHP 30-Day Rolling Volatility: Post-Event vs. Non-Event")
    ax.set_ylabel("30-day rolling volatility (%)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(loc="upper right")
    fig.tight_layout()
    _save(fig, save_path)
    return fig

if __name__ == "__main__":
    from src.acquisition import load_bsp_daily, load_events
    from src.analysis import event_volatility_comparison

    v, ev, s, st = event_volatility_comparison(load_bsp_daily(), load_events())
    print(s.to_string(index=False))
    print(st)
    plot_volatility_timeline(v, ev, save_path="figures/fig3a_volatility_timeline.png")
    plot_volatility_comparison(v, save_path="figures/fig3b_volatility_comparison.png")
