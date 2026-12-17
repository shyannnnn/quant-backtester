"""Shared fill-price helpers for every execution model."""

from typing import Literal

import pandas as pd

ExecutionModel = Literal["next_open", "same_close"]


def execution_series(
    data: pd.DataFrame,
    execution: ExecutionModel,
    signal_col: str,
    price_col: str,
    open_col: str,
) -> tuple[pd.Series, pd.Series]:
    """Return (executable signal, raw fill-base price) for each bar."""
    if execution == "next_open":
        exec_signal = data[signal_col].shift(1).fillna(0)
        fill_base = data[open_col]
    else:
        exec_signal = data[signal_col]
        fill_base = data[price_col]
    return exec_signal, fill_base


def buy_fill_price(raw_price: float, slippage: float) -> float:
    """Pay up from the raw quote to buy."""
    fill = float(raw_price) * (1.0 + slippage)
    if fill <= 0:
        raise ValueError("Fill price must be positive on a buy.")
    return fill


def sell_fill_price(raw_price: float, slippage: float) -> float:
    """Receive down from the raw quote to sell."""
    fill = float(raw_price) * (1.0 - slippage)
    if fill <= 0:
        raise ValueError("Fill price must be positive on a sell.")
    return fill


def validate_book(
    data: pd.DataFrame,
    initial_cash: float,
    execution: ExecutionModel,
    commission_rate: float,
    slippage_bps: float,
    price_col: str,
    open_col: str,
    signal_col: str | None = None,
) -> None:
    if execution not in ("next_open", "same_close"):
        raise ValueError("execution must be 'next_open' or 'same_close'.")
    if price_col not in data.columns:
        raise ValueError(f"Backtest data needs {price_col!r}.")
    if signal_col is not None and signal_col not in data.columns:
        raise ValueError(f"Backtest data needs {signal_col!r}.")
    if execution == "next_open" and open_col not in data.columns:
        raise ValueError(f"next_open fills need an {open_col!r} column.")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive.")
    if commission_rate < 0:
        raise ValueError("commission_rate cannot be negative.")
    if slippage_bps < 0:
        raise ValueError("slippage_bps cannot be negative.")
