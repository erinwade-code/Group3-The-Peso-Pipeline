# Individual Contribution Statement — Member 5: Gabriel B. Dolar

## What I built / wrote
- src/analysis.py (Q3): compute_rolling_volatility, build_event_window_mask, event_volatility_comparison, loop reference implementations (compute_rolling_volatility_loop, build_event_window_mask_loop), and verify_q3_vectorization
- src/visualization.py (Q3): plot_volatility_timeline, plot_volatility_comparison
- src/benchmark.py: runtime comparison (time.perf_counter) comparing Python loops vs. vectorized NumPy across actual (N=1,933) and scaled 25x (N=48,325) datasets
- notebooks/main.ipynb: Question 3 analysis, figures, statistical tests, and vectorization benchmark section
- docs/: Member 5 entries in contribution_log.md, responsibility_matrix.md, and member5_dolar.md

## Tests and verification I did
- Ran verify_q3_vectorization() confirming np.allclose(rtol=1e-12, atol=1e-12) between loop and NumPy stride-tricks rolling volatility and np.array_equal on the 30-day post-event boolean mask
- Verified edge cases (empty events DataFrame, single-event window, events outside date range)
- Executed src/visualization.py and src/benchmark.py end-to-end against raw BSP daily and geopolitical event datasets

## How my code was checked
- Automated numerical equivalence check against explicit Python loop reference implementations in src/analysis.py and peer PR review

## Code I reviewed
- Reviewed Member 2's data acquisition loaders (load_bsp_daily and load_events in src/acquisition.py) and Question 1 pipeline structure in notebooks/main.ipynb

## What I will explain in the video
How NumPy sliding_window_view and 2D broadcasting replace nested loops for 30-day rolling volatility and post-event masking (achieving >100x speedup), plus the Question 3 volatility findings
