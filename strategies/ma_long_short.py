"""Golden/death-cross target for a long-short moving-average book."""

import pandas as pd

from strategies.ma_crossover import moving_average_crossover


def golden_death_crossover(
    data: pd.DataFrame,
    fast: int = 10,
    slow: int = 50,
    price_col: str = "Close",
) -> pd.DataFrame:
    """Add crossover events and a long/short target from daily closes.

    Cross is 1 on a golden cross (fast crosses above slow), -1 on a death
    cross (fast crosses below slow), and 0 on every other bar.

    LS_Signal is the position to hold after that event: +1 long, -1 short,
    0 before the first cross. Between crosses the last event is held.
    """
    out = moving_average_crossover(data, fast=fast, slow=slow, price_col=price_col)

    fast_col = f"MA_{fast}"
    slow_col = f"MA_{slow}"
    prev_fast = out[fast_col].shift(1)
    prev_slow = out[slow_col].shift(1)

    golden = (out[fast_col] > out[slow_col]) & (prev_fast <= prev_slow)
    death = (out[fast_col] < out[slow_col]) & (prev_fast >= prev_slow)

    out["Cross"] = 0
    out.loc[golden, "Cross"] = 1
    out.loc[death, "Cross"] = -1
    out["LS_Signal"] = out["Cross"].where(out["Cross"] != 0).ffill().fillna(0)
    return out
