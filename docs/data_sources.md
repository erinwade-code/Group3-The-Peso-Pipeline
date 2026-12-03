# Data Sources

Four raw files in `data/raw/` feed the Peso Pipeline. Analysis scope is 2019–2026. Every file is loaded through a function in `src.acquisition`.

---

## 1. BSP Daily USD/PHP Reference Rate
- **Provider:** Bangko Sentral ng Pilipinas (BSP), Reference Exchange Rate Bulletin
- **URL:** https://bsp.gov.ph 
- **Accessed:** 2026-12-03
- **How we got it:** Erin exported it from the BSP statistical database to Excel. Loaded with `load_bsp_daily()`.
- **File:** `bsp_usdphp_daily.xlsx`
- **Coverage:** 2019-01-02 to 2026-12-03, 1,934 daily observations.
- **Limitations:** Only banking days appear. Weekends and Philippine holidays are missing, so 8 events fall on dates with no rate.
- **Join key:** `date` (daily). We also derive `month` (1st of the month) to merge with inflation.

---

## 2. BSP Monthly USD/PHP Rate
- **Provider:** BSP, Exchange Rate Statistics
- **URL:** https://bsp.gov.ph
- **Accessed:** 2026-12-03
- **How we got it:** Erin exported the monthly series to Excel. Loaded with `load_bsp_monthly()`.
- **File:** `bsp_usdphp_monthly.xlsx`
- **Coverage:** 2019-01 to 2026-12, 96 months. Columns: `avg_rate`, `eop_rate`.
- **Limitations:** Monthly averages hide intra-month swings. December 2026 is a partial month, cut off at 2026-12-03.
- **Join key:** `month` (1st of the month).

---

## 3. PSA Headline Inflation (Year-on-Year)
- **Provider:** Philippine Statistics Authority (PSA), with BSP statistical tables
- **URL:** https://psa.gov.ph <!-- TODO -->
- **Accessed:** 2026-11-05, the latest PSA update in the export
- **How we got it:** Erin exported the monthly inflation tables to Excel. Loaded with `load_inflation()`.
- **File:** `psa_inflation_monthly.xlsx`
- **Coverage:** The raw file starts in 2018 and runs to the 2026-11-05 release. We keep 96 monthly rows (2019-01 to 2026-12).
- **Limitations:** November and December 2026 have no data yet, so `inflation_pct` is NaN for both (2 missing months). The series is year-on-year change, not month-on-month.
- **Join key:** `month` (1st of the month).

---

## 4. Oil and Geopolitical Events Timeline
- **Provider:** Our own curated dataset, compiled from financial news and energy-market timelines
- **URL:** none, it lives in the repo at `data/raw/geopolitical_events_timeline.csv`
- **Accessed:** November 2026
- **How we got it:** Erin compiled it by hand with four columns: `date`, `event_type`, `event_description`, `event_severity`. Loaded with `load_events()`.
- **File:** `geopolitical_events_timeline.csv`
- **Coverage:** 35 events in the file. 23 fall inside the window (2019-09-14 to 2026-03-09), across 22 distinct months.
- **Limitations:** Choosing events and rating severity was a judgment call. Some events share a month, so we aggregate to `event_count` and `max_severity` before merging, which keeps the join 1:1.
- **Join key:** `date` for the daily merge, `month` (1st of the month) for the monthly merge.