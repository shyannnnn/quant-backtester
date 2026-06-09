from pathlib import Path

import pandas as pd
import yfinance as yf


def _normalize_tickers(tickers: str | list[str]) -> list[str]:
    if isinstance(tickers, str):
        return [tickers]
    return list(tickers)


def download_panel(
    tickers: str | list[str],
    start: str,
    end: str,
    save_dir: str | Path | None = None,
) -> pd.DataFrame:
    """
    Download close prices for one or many tickers.

    Returns a DataFrame: rows = dates, columns = ticker symbols.
    """
    tickers = _normalize_tickers(tickers)
    raw = yf.download(tickers, start=start, end=end, progress=False)

    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Close"].copy()
    else:
        prices = raw[["Close"]].copy()
        prices.columns = [tickers[0]]

    prices = prices.ffill().dropna(how="all")

    if save_dir is not None:
        save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        prices.to_csv(save_dir / "close_prices.csv")
        for ticker in prices.columns:
            prices[[ticker]].to_csv(save_dir / f"{ticker.lower()}.csv")

    return prices
