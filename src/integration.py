#MEMBER 4

"""Integration: merge daily rate, monthly inflation and events into data/processed/."""
import logging
from pathlib import Path

import pandas as pd

from src.acquisition import load_raw_file

logger = logging.getLogger(__name__)

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
START_YEAR, END_YEAR = 2019, 2026


# ---------- normalisation ----------
def _month_start(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.to_period("M").dt.to_timestamp()


def _scope(df: pd.DataFrame, col: str) -> pd.DataFrame:
    return df[df[col].dt.year.between(START_YEAR, END_YEAR)].reset_index(drop=True)


def load_inputs() -> tuple[pd.DataFrame, ...]:
    """Return (daily, monthly, inflation, events) with normalised, in-scope keys."""
    daily = load_raw_file(PROCESSED_DIR / "daily_rates_cleaned.csv",
                          ["date", "usd_php"], parse_dates=["date"])
    monthly = load_raw_file(PROCESSED_DIR / "bsp_monthly_cleaned.csv",
                          ["month", "avg_price", "eop_rate"], parse_dates=["month"])
    infl = load_raw_file(PROCESSED_DIR / "inflation_cleaned.csv",
                          ["month", "inflation_pct"], parse_dates=["month"])
    events = load_raw_file(PROCESSED_DIR / "events_cleaned.csv",
                          ["date", "event_type", "event_description", "event_severity"], parse_dates=["date"])

    daily["date"] = pd.to_datetime(daily["date"]).dt.normalize()
    events["date"] = pd.to_datetime(events["date"]).dt.normalize()
    daily["month"] = _month_start(daily["date"])
    events["month"] = _month_start(events["date"])
    monthly["month"] = _month_start(monthly["month"])
    infl["month"] = _month_start(infl["month"])

    return (_scope(daily, "date"), _scope(monthly, "month"),
            _scope(infl, "month"), _scope(events, "date"))


def aggregate_events(events: pd.DataFrame, key: str, text: bool = False) -> pd.DataFrame:
    """One row per key: count, max severity (and joined text for daily)."""
    spec = {"event_count": ("event_severity", "size"),
            "event_max_severity": ("event_severity", "max")}
    if text:
        spec["event_types"] = ("event_type", lambda s: "; ".join(sorted(set(s))))
        spec["event_descriptions"] = ("event_description", " | ".join)
    return events.groupby(key).agg(**spec).reset_index()


# ---------- checks & report ----------
def _span(s: pd.Series) -> str:
    return f"{s.min():%Y-%m-%d} to {s.max():%Y-%m-%d}" if len(s) else "n/a"


def check_key(df: pd.DataFrame, key: str, name: str, unique: bool) -> None:
    nulls, dups = int(df[key].isna().sum()), int(df[key].duplicated().sum())
    logger.info("[keys] %-18s key=%-6s nulls=%d dups=%d (unique required: %s)",
                name, key, nulls, dups, unique)
    assert nulls == 0, f"{name}.{key} has {nulls} null keys"
    assert not unique or dups == 0, f"{name}.{key} has {dups} duplicate keys"


def merge_checked(left: pd.DataFrame, right: pd.DataFrame, on: str, validate: str,
                  lname: str, rname: str) -> pd.DataFrame:
    """Left join with cardinality validation, row-count assertion and unmatched report."""
    check_key(left, on, lname, unique=validate.startswith("one_to"))
    check_key(right, on, rname, unique=validate.endswith("to_one"))
    out = left.merge(right, on=on, how="left", validate=validate)  # raises MergeError
    assert len(out) == len(left), f"{lname}+{rname}: left join changed row count"

    l_un = left[~left[on].isin(right[on])][on]
    r_un = right[~right[on].isin(left[on])][on]
    logger.info("[join] %s x %s on '%s' | cardinality %s OK", lname, rname, on, validate)
    logger.info("       rows pre: left=%d right=%d | post=%d", len(left), len(right), len(out))
    logger.info("       unmatched left : %d (%s)", len(l_un), _span(l_un))
    logger.info("       unmatched right: %d (%s)", len(r_un), _span(r_un))
    return out


# ---------- builders ----------
def build_daily(daily, infl, events) -> pd.DataFrame:
    out = merge_checked(daily, infl, "month", "many_to_one", "daily", "inflation")
    out = merge_checked(out, aggregate_events(events, "date", text=True), "date",
                        "one_to_one", "daily+infl", "events_by_day")
    out[["event_count", "event_max_severity"]] = (
        out[["event_count", "event_max_severity"]].fillna(0).astype(int))
    out[["event_types", "event_descriptions"]] = (
        out[["event_types", "event_descriptions"]].fillna(""))
    return out


def build_monthly(monthly, infl, events) -> pd.DataFrame:
    out = merge_checked(monthly, infl, "month", "one_to_one", "monthly", "inflation")
    out = merge_checked(out, aggregate_events(events, "month"), "month",
                        "one_to_one", "monthly+infl", "events_by_month")
    out[["event_count", "event_max_severity"]] = (
        out[["event_count", "event_max_severity"]].fillna(0).astype(int))
    return out


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    daily, monthly, infl, events = load_inputs()
    logger.info("=== INTEGRATION REPORT (%d-%d) ===", START_YEAR, END_YEAR)
    for name, df, key in [("daily", daily, "date"), ("monthly", monthly, "month"),
                          ("inflation", infl, "month"), ("events", events, "date")]:
        logger.info("[input] %-10s rows=%d range=%s", name, len(df), _span(df[key]))

    out_daily = build_daily(daily, infl, events)
    out_monthly = build_monthly(monthly, infl, events)

    assert out_daily["date"].is_unique, "integrated_daily has duplicate dates"
    assert out_monthly["month"].is_unique, "integrated_monthly has duplicate months"
    assert pd.api.types.is_datetime64_any_dtype(out_daily["date"])

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_daily.to_csv(PROCESSED_DIR / "integrated_daily.csv", index=False)
    out_monthly.to_csv(PROCESSED_DIR / "integrated_monthly.csv", index=False)
    logger.info("[output] integrated_daily.csv rows=%d | integrated_monthly.csv rows=%d",
                len(out_daily), len(out_monthly))
    return out_daily, out_monthly


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run()
