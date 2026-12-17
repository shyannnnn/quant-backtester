"""Side-by-side strategy comparison."""

import math

import pandas as pd


def comparison_table(named_stats: dict[str, dict]) -> pd.DataFrame:
    """Build a comparison frame from performance_stats dictionaries."""
    rows = []
    for name, stats in named_stats.items():
        rows.append(
            {
                "Strategy": name,
                "Final Value": stats["final_value"],
                "Total Return": stats["total_return"],
                "CAGR": stats["cagr"],
                "Max Drawdown": stats["max_drawdown"],
                "Sharpe": stats["sharpe"],
                "Win Rate": stats.get("win_rate"),
                "Profit Factor": stats.get("profit_factor"),
                "Realised P&L": stats.get("realised_pnl"),
                "Unrealised P&L": stats.get("unrealised_pnl"),
            }
        )
    return pd.DataFrame(rows)


def _pct(value) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "n/a"
    return f"{value * 100:.2f}%"


def _num(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _money(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    return f"${value:,.2f}"


def print_comparison(table: pd.DataFrame) -> None:
    """Print total return, CAGR, drawdown, Sharpe, win rate, profit factor."""
    shown = table.copy()
    shown["Final Value"] = shown["Final Value"].map(_money)
    shown["Total Return"] = shown["Total Return"].map(_pct)
    shown["CAGR"] = shown["CAGR"].map(_pct)
    shown["Max Drawdown"] = shown["Max Drawdown"].map(_pct)
    shown["Sharpe"] = shown["Sharpe"].map(_num)
    shown["Win Rate"] = shown["Win Rate"].map(_pct)
    shown["Profit Factor"] = shown["Profit Factor"].map(_num)
    shown["Realised P&L"] = shown["Realised P&L"].map(_money)
    shown["Unrealised P&L"] = shown["Unrealised P&L"].map(_money)
    print("Strategy comparison")
    print(shown.to_string(index=False))
