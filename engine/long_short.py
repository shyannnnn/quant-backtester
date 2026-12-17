"""Long-short MA book: flip on golden and death crosses.

Assumptions (shorts and margin)
-------------------------------
- Shares to short are always available. There is no locate, borrow cap,
  or forced buy-in.
- No extra leverage. After any close, short notional equals remaining cash,
  so the book is sized at 1x equity.
- Short proceeds stay as cash. Mark-to-market equity is
  cash + signed_shares * close.
- Covering a short may drive cash negative if the name has rallied. That
  debit is treated as unlimited margin at 0% interest. There are no
  margin calls or liquidations.
- Idle cash and short proceeds earn no interest.
- Borrow cost accrues daily while short:
  abs(shares) * close * annual_borrow_rate / 252.
  Default annual_borrow_rate is 1% (easy-to-borrow names such as AAPL).
"""

from typing import Literal

import pandas as pd

from engine.fills import (
    buy_fill_price,
    execution_series,
    sell_fill_price,
    validate_book,
)

ExecutionModel = Literal["next_open", "same_close"]
TRADING_DAYS = 252


def run_long_short_backtest(
    data: pd.DataFrame,
    initial_cash: float,
    price_col: str = "Close",
    open_col: str = "Open",
    signal_col: str = "LS_Signal",
    execution: ExecutionModel = "next_open",
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
    borrow_rate: float = 0.01,
) -> pd.DataFrame:
    """All-in long/short book. Target +1 is long, -1 is short, 0 is flat.

    A golden-cross target of +1 covers any short then buys. A death-cross
    target of -1 sells any long then shorts. If the target does not change,
    the current position is held. Fills use the same next-open (or
    same-close) model as the long-only engine.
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
    if borrow_rate < 0:
        raise ValueError("borrow_rate cannot be negative.")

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
    borrow_costs = []
    fills: list[dict] = []

    def record(ts, action, qty, raw, fill, fee, slip) -> None:
        fills.append(
            {
                "date": ts,
                "action": action,
                "shares": qty,
                "raw_price": raw,
                "fill_price": fill,
                "commission": fee,
                "slippage": slip,
            }
        )

    def buy_long(ts, raw) -> tuple[float, float, float]:
        nonlocal cash, shares
        fill = buy_fill_price(raw, slippage)
        cost_per_share = fill * (1.0 + commission_rate)
        qty = cash / cost_per_share
        fee = qty * fill * commission_rate
        slip = qty * (fill - raw)
        cash = 0.0
        shares = qty
        record(ts, "open_long", qty, raw, fill, fee, slip)
        return fill, fee, slip

    def sell_long(ts, raw) -> tuple[float, float, float]:
        nonlocal cash, shares
        qty = shares
        fill = sell_fill_price(raw, slippage)
        gross = qty * fill
        fee = gross * commission_rate
        slip = qty * (raw - fill)
        cash = gross - fee
        shares = 0.0
        record(ts, "close_long", qty, raw, fill, fee, slip)
        return fill, fee, slip

    def open_short(ts, raw) -> tuple[float, float, float]:
        nonlocal cash, shares
        fill = sell_fill_price(raw, slippage)
        qty = cash / fill
        fee = qty * fill * commission_rate
        slip = qty * (raw - fill)
        cash = cash + qty * fill - fee
        shares = -qty
        record(ts, "open_short", qty, raw, fill, fee, slip)
        return fill, fee, slip

    def cover_short(ts, raw) -> tuple[float, float, float]:
        nonlocal cash, shares
        qty = abs(shares)
        fill = buy_fill_price(raw, slippage)
        cost = qty * fill * (1.0 + commission_rate)
        fee = qty * fill * commission_rate
        slip = qty * (fill - raw)
        cash = cash - cost
        shares = 0.0
        record(ts, "close_short", qty, raw, fill, fee, slip)
        return fill, fee, slip

    for i in range(len(out)):
        target = exec_signal.iloc[i]
        mark_price = float(out[price_col].iloc[i])
        base_price = float(fill_base.iloc[i])
        ts = out.index[i]
        fee = 0.0
        slip_cost = 0.0
        fill_price = float("nan")
        trade = 0

        if target == 1:
            if shares < 0:
                fill_price, fee, slip_cost = cover_short(ts, base_price)
                trade = 1
            if shares == 0 and cash > 0:
                f, c, s = buy_long(ts, base_price)
                fill_price = f
                fee += c
                slip_cost += s
                trade = 1
        elif target == -1:
            if shares > 0:
                fill_price, fee, slip_cost = sell_long(ts, base_price)
                trade = -1
            if shares == 0 and cash > 0:
                f, c, s = open_short(ts, base_price)
                fill_price = f
                fee += c
                slip_cost += s
                trade = -1

        borrow = 0.0
        if shares < 0:
            borrow = abs(shares) * mark_price * borrow_rate / TRADING_DAYS
            cash -= borrow

        cash_path.append(cash)
        share_path.append(shares)
        trades.append(trade)
        fill_prices.append(fill_price)
        fill_bases.append(base_price)
        fees.append(fee)
        slippage_costs.append(slip_cost)
        borrow_costs.append(borrow)
        portfolio_values.append(cash + shares * mark_price)

    out["Exec_Signal"] = exec_signal.to_numpy()
    out["Trade"] = trades
    out["Fill_Base"] = fill_bases
    out["Fill_Price"] = fill_prices
    out["Fee"] = fees
    out["Slippage_Cost"] = slippage_costs
    out["Borrow_Cost"] = borrow_costs
    out["Cash"] = cash_path
    out["Shares"] = share_path
    out["Portfolio_Value"] = portfolio_values
    out.attrs["fills"] = pd.DataFrame(fills)
    out.attrs["strategy"] = "long_short"
    out.attrs["borrow_rate"] = borrow_rate
    return out
