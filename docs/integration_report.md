# Integration Report (2019–2026 Scope)

## Summary of Joins & Verification Checks
- **Daily Pipeline (`integrated_daily.csv` — 1,934 rows):** Left-joined daily BSP USD/PHP rates (`2019-01-02` to `2026-12-03`) with monthly PSA inflation (`many_to_one` on `month`, `0` unmatched) and daily aggregated geopolitical events (`one_to_one` on `date`).
- **Multi-Event Date Handling:** Geopolitical events were grouped by `date` (`event_count`, `event_max_severity`) prior to merging so multi-event dates did not duplicate daily exchange-rate rows.
- **Unmatched Daily Events (`8` of `23`):** Eight geopolitical events occurred on weekends or non-trading holidays with no BSP daily trading quote; all `22` unique event-months matched `100%` (`0` unmatched) in the monthly merge.
- **Monthly Pipeline (`integrated_monthly.csv` — 96 rows):** Merged monthly BSP rates (`avg_rate`, `eop_rate`) with monthly PSA inflation (`one_to_one` on `month`, `2019-01-01` to `2026-12-01`) and monthly event counts (`0` duplicate keys, `2` missing `inflation_pct` rows at Nov–Dec 2026 due to PSA cutoff).

## Verification Log Output
```text
=== INTEGRATION REPORT (2019-2026) ===
[input] daily      rows=1934 range=2019-01-02 to 2026-12-03
[input] monthly    rows=96 range=2019-01-01 to 2026-12-01
[input] inflation  rows=96 range=2019-01-01 to 2026-12-01
[input] events     rows=23 range=2019-09-14 to 2026-03-09
[keys] daily              key=month  nulls=0 dups=1838 (unique required: False)
[keys] inflation          key=month  nulls=0 dups=0 (unique required: True)
[join] daily x inflation on 'month' | cardinality many_to_one OK
       rows pre: left=1934 right=96 | post=1934
       unmatched left : 0 (n/a)
       unmatched right: 0 (n/a)
[keys] daily+infl         key=date   nulls=0 dups=0 (unique required: True)
[keys] events_by_day      key=date   nulls=0 dups=0 (unique required: True)
[join] daily+infl x events_by_day on 'date' | cardinality one_to_one OK
       rows pre: left=1934 right=23 | post=1934
       unmatched left : 1919 (2019-01-02 to 2026-12-03)
       unmatched right: 8 (2019-09-14 to 2026-03-01)
[keys] monthly            key=month  nulls=0 dups=0 (unique required: True)
[keys] inflation          key=month  nulls=0 dups=0 (unique required: True)
[join] monthly x inflation on 'month' | cardinality one_to_one OK
       rows pre: left=96 right=96 | post=96
       unmatched left : 0 (n/a)
       unmatched right: 0 (n/a)
[keys] monthly+infl       key=month  nulls=0 dups=0 (unique required: True)
[keys] events_by_month    key=month  nulls=0 dups=0 (unique required: True)
[join] monthly+infl x events_by_month on 'month' | cardinality one_to_one OK
       rows pre: left=96 right=22 | post=96
       unmatched left : 74 (2019-01-01 to 2026-12-01)
       unmatched right: 0 (n/a)
[output] integrated_daily.csv rows=1934 | integrated_monthly.csv rows=96
```