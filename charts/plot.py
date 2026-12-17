"""Charts for prices, signals, and the equity curve."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_price_and_averages(
    data: pd.DataFrame,
    ticker: str,
    fast: int = 10,
    slow: int = 50,
    save_path: str | Path | None = None,
) -> None:
    """Plot close price with moving averages and executed trades."""
    plt.figure(figsize=(14, 7))
    plt.plot(data.index, data["Close"], label=f"{ticker} Close")
    plt.plot(data.index, data[f"MA_{fast}"], label=f"{fast}-Day MA")
    plt.plot(data.index, data[f"MA_{slow}"], label=f"{slow}-Day MA")

    if "Trade" in data.columns:
        buys = data[data["Trade"] == 1]
        sells = data[data["Trade"] == -1]
        if not buys.empty:
            plt.scatter(
                buys.index,
                buys["Fill_Price"] if "Fill_Price" in buys else buys["Close"],
                marker="^",
                color="green",
                s=60,
                zorder=5,
                label="Buy fill",
            )
        if not sells.empty:
            plt.scatter(
                sells.index,
                sells["Fill_Price"] if "Fill_Price" in sells else sells["Close"],
                marker="v",
                color="red",
                s=60,
                zorder=5,
                label="Sell fill",
            )

    plt.title(f"{ticker} Moving Average Strategy")
    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.legend()
    plt.tight_layout()
    if save_path is not None:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(path)
    plt.show()


def plot_portfolio(
    data: pd.DataFrame,
    save_path: str | Path | None = None,
    compare_col: str | None = None,
    compare_label: str = "Comparison",
) -> None:
    """Plot portfolio value over the backtest."""
    plt.figure(figsize=(14, 7))
    plt.plot(data.index, data["Portfolio_Value"], label="Next-open fill (with costs)")
    if compare_col and compare_col in data.columns:
        plt.plot(data.index, data[compare_col], label=compare_label, alpha=0.8)
    plt.title("Portfolio Performance")
    plt.xlabel("Date")
    plt.ylabel("Portfolio Value")
    plt.legend()
    plt.tight_layout()
    if save_path is not None:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(path)
    plt.show()
