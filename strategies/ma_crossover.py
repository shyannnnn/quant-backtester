"""Moving-average crossover signals."""

from numbers import Integral

import pandas as pd


def moving_average_crossover(
    data: pd.DataFrame,
    fast: int = 10,
    slow: int = 50,
    price_col: str = "Close",
) -> pd.DataFrame:
    """Add fast/slow moving averages and a long/cash signal from daily closes.

    Signal is 1 when the fast average is above the slow average,
    -1 when it is below, and 0 when they are equal or not yet defined.
    The engine treats 1 as go long and -1 as go to cash. It does not short.
    """
    if (
        isinstance(fast, bool)
        or isinstance(slow, bool)
        or not isinstance(fast, Integral)
        or not isinstance(slow, Integral)
        or fast <= 0
        or slow <= 0
    ):
        raise ValueError("fast and slow windows must be positive integers.")
    if fast >= slow:
        raise ValueError(f"fast window ({fast}) must be shorter than slow window ({slow}).")
    if price_col not in data.columns:
        raise ValueError(f"Price column {price_col!r} is missing from the data.")

    out = data.copy()
    fast_col = f"MA_{fast}"
    slow_col = f"MA_{slow}"
    out[fast_col] = out[price_col].rolling(window=fast).mean()
    out[slow_col] = out[price_col].rolling(window=slow).mean()

    out["Signal"] = 0
    out.loc[out[fast_col] > out[slow_col], "Signal"] = 1
    out.loc[out[fast_col] < out[slow_col], "Signal"] = -1
    return out
