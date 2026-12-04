# Data Dictionary: The Peso Pipeline

**Maintained by:** Neo Carl Jacinto (Member 1)  
**Scope:** All raw datasets in `data/raw/` (as loaded by `src/acquisition.py` for the 2019-2026 study window) plus derived analytical columns produced in `src/analysis.py`.

---

## 1. BSP Daily USD/PHP Reference Rate (`data/raw/bsp_usdphp_daily.xlsx`)
* **Raw workbook:** Sheet `daily` (`1,670 rows x 13 cols`, stacked Day 1-31 x Jan-Dec year blocks covering 1978-present; missing/non-trading days marked `..`, `...`, or ellipsis).
* **Loader:** `src.acquisition.load_bsp_daily()` (reshaped to long format, restricted to 2019-2026).
* **Validated shape:** `1,934 rows x 2 columns` | **Date range:** `2019-01-02` to `2026-12-03` (weekdays only).

| Column Name | Data Type | Units / Format | Allowed Values / Observed Range | Missing Values | Description & Source Notes |
|---|---|---|---|---|---|
| `date` | `datetime64[ns]` | `YYYY-MM-DD` (ISO date) | `2019-01-02` to `2026-12-03`; unique trading weekdays | 0 (0.00%) | Business date of the Bangko Sentral ng Pilipinas (BSP) daily USD/PHP reference exchange rate. Weekends and holidays have no rate and are dropped during reshaping. |
| `usd_php` | `float64` | Philippine Pesos (PHP) per 1 US Dollar (USD) | Domain: `20.0` to `100.0`; Observed: `47.666` to `64.061` (mean `54.5364`, std `4.0985`) | 0 (0.00%) | Daily BSP USD/PHP reference exchange rate. Higher values indicate a weaker Philippine peso relative to the US dollar. |

---

## 2. BSP Monthly USD/PHP Reference Rate (`data/raw/bsp_usdphp_monthly.xlsx`)
* **Raw workbook:** Sheet `monthly` (`994 rows x 5 cols`, covering 1945-present; unavailable values marked `n.a.`).
* **Loader:** `src.acquisition.load_bsp_monthly()` (restricted to 2019-2026).
* **Validated shape:** `96 rows x 3 columns` | **Date range:** `2019-01-01` to `2026-12-01` (matches daily-derived monthly averages across all 95 overlapping months within `2.84e-14` PHP).

| Column Name | Data Type | Units / Format | Allowed Values / Observed Range | Missing Values | Description & Source Notes |
|---|---|---|---|---|---|
| `month` | `datetime64[ns]` | `YYYY-MM-01` (month start) | `2019-01-01` to `2026-12-01`; unique, aligned to day 1 | 0 (0.00%) | Calendar month represented as the first day of the month. |
| `avg_rate` | `float64` | PHP per 1 USD | Domain: `20.0` to `100.0`; Observed: `47.955150` to `63.558105` (mean `54.5155`, std `4.0867`) | 1 (1.04%, `2026-12-01`) | Official BSP monthly average USD/PHP reference exchange rate. Used as the reconciliation benchmark for `bsp_usdphp_daily.xlsx`. |
| `eop_rate` | `float64` | PHP per 1 USD | Domain: `20.0` to `100.0`; Observed: `47.901` to `63.852` (mean `54.6198`, std `4.1683`) | 1 (1.04%, `2026-12-01`) | Official BSP end-of-period (last trading day of the month) USD/PHP exchange rate. |

---

## 3. PSA Monthly Headline Inflation Rate (`data/raw/psa_inflation_monthly.xlsx`)
* **Raw workbook:** Sheet `2M4ACP23` (`44 rows x 106 cols`, wide table by year and month; 2018=100 base year; unavailable cells marked `..`; latest update `2026-11-05`).
* **Loader:** `src.acquisition.load_inflation()` (extracts `PHILIPPINES / 0 - ALL ITEMS`, skipping annual `Ave` columns).
* **Validated shape:** `96 rows x 2 columns` | **Date range:** `2019-01-01` to `2026-12-01`.

| Column Name | Data Type | Units / Format | Allowed Values / Observed Range | Missing Values | Description & Source Notes |
|---|---|---|---|---|---|
| `month` | `datetime64[ns]` | `YYYY-MM-01` (month start) | `2019-01-01` to `2026-12-01`; unique, aligned to day 1 | 0 (0.00%) | Reference calendar month of the national headline inflation release. |
| `inflation_pct` | `float64` | Percent (`%`, year-on-year) | Domain: `-10.0` to `30.0`; Observed: `0.5` to `8.7` (mean `3.8447`, std `2.0160`) | 2 (2.08%, `2026-11-01` & `2026-12-01`) | Year-on-year percentage change in the Philippine Consumer Price Index (CPI, 2018=100, All Items, All Income Households) published by the Philippine Statistics Authority (PSA). |

---

## 4. Geopolitical Events Timeline (`data/raw/geopolitical_events_timeline.csv`)
* **Raw CSV:** `35 rows x 4 columns` spanning `2010-04-20` to `2026-03-09`.
* **Loader:** `src.acquisition.load_events()` (restricted to 2019-2026).
* **Validated shape:** `23 rows x 4 columns` | **Date range:** `2019-09-14` to `2026-03-09`.

| Column Name | Data Type | Units / Format | Allowed Values / Observed Range | Missing Values | Description & Source Notes |
|---|---|---|---|---|---|
| `date` | `datetime64[ns]` | `YYYY-MM-DD` (ISO date) | `2019-09-14` to `2026-03-09` (full CSV: `2010-04-20` to `2026-03-09`) | 0 (0.00%) | Date on which the major global geopolitical or energy-supply shock occurred or began. |
| `event_type` | `object` (`str`) | Lowercase snake_case tag | 11 categories in 2019-2026: `attack`, `blockade`, `blockage`, `conflict`, `energy_crisis`, `market_crash`, `market_shift`, `oil_price_war`, `opec`, `sanctions`, `war` | 0 (0.00%) | Categorical classification of the geopolitical or oil-market shock. |
| `event_description` | `object` (`str`) | Free-text summary | Non-empty string (e.g., `"Russia invades Ukraine"`, `"Closure of Strait of Hormuz shipping lane"`) | 0 (0.00%) | Concise description identifying the historical event. |
| `event_severity` | `int64` | Ordinal integer scale (`1-10`) | Domain: integers `1` to `10`; Observed (2019-2026): `7` to `10` (full CSV: `6` to `10`) | 0 (0.00%) | Assigned impact severity score, where `10` indicates the most severe geopolitical/energy disruption. |

---

## 5. Derived Analytical Columns (`src/analysis.py` — Question 1)
* **Source:** Generated dynamically in `notebooks/main.ipynb` from validated BSP daily rates via `add_log_returns()`, `to_monthly()`, and `seasonality_by_month()`.

| Column Name | Source Function | Data Type | Units / Format | Description |
|---|---|---|---|---|
| `log_return` | `add_log_returns()` | `float64` | Natural log difference (dimensionless) | Daily log return `ln(usd_php_t) - ln(usd_php_{t-1})` across consecutive observed business days (`NaN` on the first row). |
| `usd_php_avg` | `to_monthly()` | `float64` | PHP per 1 USD | Arithmetic mean of daily `usd_php` within each calendar month (months with `< 10` observations are excluded). |
| `n_obs` | `to_monthly()` | `int64` | Count (business days) | Number of daily BSP rate observations included in each monthly average. |
| `pct_change` | `to_monthly()` | `float64` | Percent (`%`, month-over-month) | Percentage change in `usd_php_avg` relative to the previous month (`NaN` on the first month). |
| `cal_month` | `seasonality_by_month()` | `int32` | Integer `1` (Jan) to `12` (Dec) | Calendar month index used to group `pct_change` for seasonal averages and the Kruskal-Wallis test. |
