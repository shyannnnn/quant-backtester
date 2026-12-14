"""Performance statistics for a backtest equity curve."""

import math

import pandas as pd

TRADING_DAYS = 252


def performance_stats(
    data: pd.DataFrame,
    initial_cash: float,
    execution: str | None = None,
    commission_rate: float | None = None,
    slippage_bps: float | None = None,
) -> dict:
    """Summarize an equity curve stored in Portfolio_Value."""
    equity = data["Portfolio_Value"]
    final_value = float(equity.iloc[-1])
    total_return = (final_value - initial_cash) / initial_cash

    years = len(equity) / TRADING_DAYS
    cagr = (final_value / initial_cash) ** (1 / years) - 1 if years > 0 else float("nan")

    drawdown = equity / equity.cummax() - 1
    max_drawdown = float(drawdown.min())

    daily_returns = equity.pct_change().dropna()
    volatility = float(daily_returns.std())
    if volatility == 0 or math.isnan(volatility):
        sharpe = float("nan")
    else:
        sharpe = float(daily_returns.mean() / volatility * math.sqrt(TRADING_DAYS))

    n_buys = int((data["Trade"] == 1).sum()) if "Trade" in data.columns else 0
    n_sells = int((data["Trade"] == -1).sum()) if "Trade" in data.columns else 0
    total_fees = float(data["Fee"].sum()) if "Fee" in data.columns else 0.0

    return {
        "final_value": final_value,
        "total_return": total_return,
        "cagr": cagr,
        "max_drawdown": max_drawdown,
        "sharpe": sharpe,
        "n_buys": n_buys,
        "n_sells": n_sells,
        "total_fees": total_fees,
        "execution": execution,
        "commission_rate": commission_rate,
        "slippage_bps": slippage_bps,
    }


def print_report(stats: dict, title: str | None = None) -> None:
    """Print the backtest summary."""
    if title:
        print(title)
    if stats.get("execution"):
        print(f"Execution: {stats['execution']}")
    if stats.get("commission_rate") is not None:
        print(f"Commission: {stats['commission_rate'] * 100:.2f}% of notional")
    if stats.get("slippage_bps") is not None:
        print(f"Slippage: {stats['slippage_bps']:.1f} bps")
    print(f"Final Portfolio Value: ${stats['final_value']:.2f}")
    print(f"Total Return: {stats['total_return'] * 100:.2f}%")
    print(f"CAGR: {stats['cagr'] * 100:.2f}%")
    print(f"Max Drawdown: {stats['max_drawdown'] * 100:.2f}%")
    sharpe = stats["sharpe"]
    sharpe_text = "n/a" if math.isnan(sharpe) else f"{sharpe:.2f}"
    print(f"Sharpe Ratio: {sharpe_text}")
    print(f"Trades: {stats['n_buys']} buys, {stats['n_sells']} sells")
    print(f"Total Fees: ${stats['total_fees']:.2f}")
