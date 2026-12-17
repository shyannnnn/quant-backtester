"""Download and store daily OHLCV prices."""

from pathlib import Path

import pandas as pd
import yfinance as yf


def download_prices(
    ticker: str,
    start: str,
    end: str,
    auto_adjust: bool = True,
) -> pd.DataFrame:
    """Download daily prices with an explicit Yahoo Finance adjustment policy."""
    data = yf.download(
        ticker,
        start=start,
        end=end,
        progress=False,
        auto_adjust=auto_adjust,
    )
    if data.empty:
        raise ValueError(f"No price data returned for {ticker} from {start} to {end}.")

    # yfinance often returns MultiIndex columns like ("Close", "AAPL").
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    return data


def save_prices(data: pd.DataFrame, path: str | Path) -> Path:
    """Write a price frame to CSV and return the path that was written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(path)
    return path
