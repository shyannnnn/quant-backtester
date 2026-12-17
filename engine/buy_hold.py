"""Buy-and-hold benchmark with the same cost model as the active books."""

from typing import Literal

import pandas as pd

from engine.fills import buy_fill_price, validate_book

ExecutionModel = Literal["next_open", "same_close"]


def run_buy_and_hold(
    data: pd.DataFrame,
    initial_cash: float,
    price_col: str = "Close",
    open_col: str = "Open",
    execution: ExecutionModel = "next_open",
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
) -> pd.DataFrame:
    """Buy once and hold through the last close.

    next_open: buy at the first session's open (there is no signal to lag).
    same_close: buy at the first session's close.

    Commission and slippage match the active strategies. The position is
    not sold at the end of the sample, so P&L stays unrealised.
    """
    validate_book(
        data,
        initial_cash,
        execution,
        commission_rate,
        slippage_bps,
        price_col,
        open_col,
        signal_col=None,
    )

    out = data.copy()
    slippage = slippage_bps / 10_000.0
    fill_base = out[open_col] if execution == "next_open" else out[price_col]

    cash = float(initial_cash)
    shares = 0.0
    bought = False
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
        mark_price = float(out[price_col].iloc[i])
        base_price = float(fill_base.iloc[i])
        ts = out.index[i]
        trade = 0
        fill_price = float("nan")
        fee = 0.0
        slip_cost = 0.0

        if not bought and cash > 0 and base_price > 0:
            fill_price = buy_fill_price(base_price, slippage)
            cost_per_share = fill_price * (1.0 + commission_rate)
            shares = cash / cost_per_share
            fee = shares * fill_price * commission_rate
            slip_cost = shares * (fill_price - base_price)
            cash = 0.0
            trade = 1
            bought = True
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

        cash_path.append(cash)
        share_path.append(shares)
        trades.append(trade)
        fill_prices.append(fill_price)
        fill_bases.append(base_price)
        fees.append(fee)
        slippage_costs.append(slip_cost)
        portfolio_values.append(cash + shares * mark_price)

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
    out.attrs["strategy"] = "buy_hold"
    return out
