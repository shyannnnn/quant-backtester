from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from engine.backtest import BacktestResult


def plot_price_and_mas(
    prices: pd.Series,
    ticker: str,
    fast: int = 10,
    slow: int = 50,
    save_path: str | Path | None = None,
    show: bool = True,
) -> None:
    fast_ma = prices.rolling(window=fast).mean()
    slow_ma = prices.rolling(window=slow).mean()

    plt.figure(figsize=(14, 7))
    plt.plot(prices.index, prices, label=f"{ticker} Close Price")
    plt.plot(fast_ma.index, fast_ma, label=f"{fast}-Day MA")
    plt.plot(slow_ma.index, slow_ma, label=f"{slow}-Day MA")
    plt.title(f"{ticker} Moving Average Strategy")
    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.legend()

    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path)

    if show:
        plt.show()
    else:
        plt.close()


def plot_portfolio(
    portfolio: pd.DataFrame,
    portfolio_col: str = "Portfolio_Value",
    save_path: str | Path | None = None,
    show: bool = True,
) -> None:
    plt.figure(figsize=(14, 7))
    plt.plot(portfolio.index, portfolio[portfolio_col], label="Portfolio Value")
    plt.title("Portfolio Performance")
    plt.xlabel("Date")
    plt.ylabel("Portfolio Value")
    plt.legend()

    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path)

    if show:
        plt.show()
    else:
        plt.close()


def plot_per_ticker_values(
    result: BacktestResult,
    save_path: str | Path | None = None,
    show: bool = True,
) -> None:
    plt.figure(figsize=(14, 7))
    for ticker in result.tickers:
        plt.plot(result.portfolio.index, result.portfolio[ticker], label=ticker)
    plt.plot(
        result.portfolio.index,
        result.portfolio["Portfolio_Value"],
        label="Total",
        linewidth=2,
        color="black",
    )
    plt.title("Per-Ticker Portfolio Value")
    plt.xlabel("Date")
    plt.ylabel("Value ($)")
    plt.legend()

    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path)

    if show:
        plt.show()
    else:
        plt.close()
