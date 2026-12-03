import numpy as np, pandas as pd
from src.analysis import add_log_returns, to_monthly

toy = pd.DataFrame({"date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]),
                    "usd_php": [50.0, 50.0, 100.0]})
out = add_log_returns(toy)
assert out["log_return"].iloc[1] == 0
assert np.isclose(out["log_return"].iloc[2], np.log(2))

days = pd.date_range("2024-01-01", periods=12)            # 12 days in Jan
feb = pd.date_range("2024-02-01", periods=12)             # 12 days in Feb
toy2 = pd.DataFrame({"date": days.append(feb),
                     "usd_php": [50.0] * 12 + [51.0] * 12})
m = to_monthly(toy2)
assert np.isclose(m["usd_php_avg"].iloc[0], 50.0)
assert np.isclose(m["pct_change"].iloc[1], 2.0)           # (51-50)/50*100
print("All checks passed")