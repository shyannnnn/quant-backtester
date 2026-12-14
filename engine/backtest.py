"""Portfolio simulation with a configurable fill model."""

from typing import Literal

import pandas as pd

ExecutionModel = Literal["next_open", "same_close"]


def run_backtest(
    data: pd.DataFrame,
    initial_cash: float,
    price_col: str = "Close",
    open_col: str = "Open",
    signal_col: str = "Signal",
    execution: ExecutionModel = "next_open",
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
) -> pd.DataFrame:
    """Simulate an all-in / all-out book from a daily close signal.

    Signal 1 means go long. Signal -1 means go to cash. Signal 0 holds.
    The engine does not short.

    next_open (default):
        The close of day t is only used to form the signal. The trade is
        filled at day t+1's open, then the book is marked at day t+1's close.

    same_close:
        Trade at the same bar's close. That is the old look-ahead fill.

    Costs:
        slippage_bps moves a buy up and a sell down from the fill price.
        commission_rate is a fraction of trade notional taken on each fill.
        Buys are sized so cash covers fill plus commission.
    """
    if execution not in ("next_open", "same_close"):
        raise ValueError("execution must be 'next_open' or 'same_close'.")
    if price_col not in data.columns or signal_col not in data.columns:
        raise ValueError(f"Backtest data needs {price_col!r} and {signal_col!r} columns.")
    if execution == "next_open" and open_col not in data.columns:
        raise ValueError(f"next_open fills need an {open_col!r} column.")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive.")
    if commission_rate < 0:
        raise ValueError("commission_rate cannot be negative.")
    if slippage_bps < 0:
        raise ValueError("slippage_bps cannot be negative.")

    out = data.copy()
    slippage = slippage_bps / 10_000.0

    if execution == "next_open":
        # Close-t signal is not tradable until the next session's open.
        exec_signal = out[signal_col].shift(1).fillna(0)
        fill_base = out[open_col]
    else:
        exec_signal = out[signal_col]
        fill_base = out[price_col]

    cash = float(initial_cash)
    shares = 0.0
    portfolio_values = []
    cash_path = []
    share_path = []
    trades = []
    fill_prices = []
    fees = []

    for i in range(len(out)):
        signal = exec_signal.iloc[i]
        mark_price = out[price_col].iloc[i]
        base_price = fill_base.iloc[i]
        trade = 0
        fill_price = float("nan")
        fee = 0.0

        if signal == 1 and cash > 0:
            fill_price = float(base_price) * (1.0 + slippage)
            cost_per_share = fill_price * (1.0 + commission_rate)
            if cost_per_share <= 0:
                raise ValueError("Fill price must be positive on a buy.")
            shares = cash / cost_per_share
            fee = shares * fill_price * commission_rate
            cash = 0.0
            trade = 1
        elif signal == -1 and shares > 0:
            fill_price = float(base_price) * (1.0 - slippage)
            if fill_price <= 0:
                raise ValueError("Fill price must be positive on a sell.")
            gross = shares * fill_price
            fee = gross * commission_rate
            cash = gross - fee
            shares = 0.0
            trade = -1

        cash_path.append(cash)
        share_path.append(shares)
        trades.append(trade)
        fill_prices.append(fill_price)
        fees.append(fee)
        portfolio_values.append(cash + shares * mark_price)

    out["Exec_Signal"] = exec_signal.to_numpy()
    out["Trade"] = trades
    out["Fill_Price"] = fill_prices
    out["Fee"] = fees
    out["Cash"] = cash_path
    out["Shares"] = share_path
    out["Portfolio_Value"] = portfolio_values
    return out
