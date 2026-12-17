"""Long-only portfolio simulation with a configurable fill model."""

from typing import Literal

import pandas as pd

from engine.fills import (
    buy_fill_price,
    execution_series,
    sell_fill_price,
    validate_book,
)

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
    """Simulate an all-in / all-out long-only book from a daily close signal.

    Signal 1 means go long. Signal -1 means go to cash. Signal 0 holds.
    The engine does not short. This function is the original long-only book.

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
    validate_book(
        data,
        initial_cash,
        execution,
        commission_rate,
        slippage_bps,
        price_col,
        open_col,
        signal_col,
    )

    out = data.copy()
    slippage = slippage_bps / 10_000.0
    exec_signal, fill_base = execution_series(out, execution, signal_col, price_col, open_col)

    cash = float(initial_cash)
    shares = 0.0
    portfolio_values = []
    cash_path = []
    share_path = []
    trades = []
    fill_prices = []
    fill_bases = []
    fees = []
    slippage_costs = []
    fills: list[dict] = []

    for i in range(len(out)):
        signal = exec_signal.iloc[i]
        mark_price = out[price_col].iloc[i]
        base_price = float(fill_base.iloc[i])
        ts = out.index[i]
        trade = 0
        fill_price = float("nan")
        fee = 0.0
        slip_cost = 0.0

        if signal == 1 and cash > 0:
            fill_price = buy_fill_price(base_price, slippage)
            cost_per_share = fill_price * (1.0 + commission_rate)
            shares = cash / cost_per_share
            fee = shares * fill_price * commission_rate
            slip_cost = shares * (fill_price - base_price)
            cash = 0.0
            trade = 1
            fills.append(
                {
                    "date": ts,
                    "action": "open_long",
                    "shares": shares,
                    "raw_price": base_price,
                    "fill_price": fill_price,
                    "commission": fee,
                    "slippage": slip_cost,
                }
            )
        elif signal == -1 and shares > 0:
            qty = shares
            fill_price = sell_fill_price(base_price, slippage)
            gross = qty * fill_price
            fee = gross * commission_rate
            slip_cost = qty * (base_price - fill_price)
            cash = gross - fee
            shares = 0.0
            trade = -1
            fills.append(
                {
                    "date": ts,
                    "action": "close_long",
                    "shares": qty,
                    "raw_price": base_price,
                    "fill_price": fill_price,
                    "commission": fee,
                    "slippage": slip_cost,
                }
            )

        cash_path.append(cash)
        share_path.append(shares)
        trades.append(trade)
        fill_prices.append(fill_price)
        fill_bases.append(base_price)
        fees.append(fee)
        slippage_costs.append(slip_cost)
        portfolio_values.append(cash + shares * mark_price)

    out["Exec_Signal"] = exec_signal.to_numpy()
    out["Trade"] = trades
    out["Fill_Base"] = fill_bases
    out["Fill_Price"] = fill_prices
    out["Fee"] = fees
    out["Slippage_Cost"] = slippage_costs
    out["Borrow_Cost"] = 0.0
    out["Cash"] = cash_path
    out["Shares"] = share_path
    out["Portfolio_Value"] = portfolio_values
    out.attrs["fills"] = pd.DataFrame(fills)
    out.attrs["strategy"] = "long_only"
    return out
