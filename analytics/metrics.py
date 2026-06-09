import pandas as pd

from engine.backtest import BacktestResult


def total_return_pct(final_value: float, initial_cash: float) -> float:
    return ((final_value - initial_cash) / initial_cash) * 100


def buy_and_hold_return_pct(
    prices: pd.DataFrame,
    initial_cash: float,
) -> float:
    """Equal-weight buy-and-hold: split cash across tickers, hold from first to last bar."""
    n_tickers = len(prices.columns)
    cash_per_ticker = initial_cash / n_tickers
    final_value = 0.0

    for ticker in prices.columns:
        series = prices[ticker].dropna()
        if series.empty:
            continue
        shares = cash_per_ticker / series.iloc[0]
        final_value += shares * series.iloc[-1]

    return total_return_pct(final_value, initial_cash)


def per_ticker_returns_pct(result: BacktestResult) -> pd.Series:
    """Return % per ticker sleeve (each started with initial_cash / N)."""
    initial_per_ticker = result.initial_cash / len(result.tickers)
    returns = {}

    for ticker in result.tickers:
        start = result.portfolio[ticker].iloc[0]
        end = result.portfolio[ticker].iloc[-1]
        if start > 0:
            returns[ticker] = ((end - initial_per_ticker) / initial_per_ticker) * 100
        else:
            returns[ticker] = 0.0

    return pd.Series(returns)


def max_drawdown_pct(portfolio_values: pd.Series) -> float:
    """Largest peak-to-trough decline as a positive percentage."""
    peak = portfolio_values.cummax()
    drawdown = (portfolio_values - peak) / peak
    return abs(drawdown.min()) * 100


def summarize(result: BacktestResult) -> dict:
    portfolio = result.portfolio[result.portfolio_col]
    strategy_return = total_return_pct(result.final_value, result.initial_cash)
    benchmark_return = buy_and_hold_return_pct(result.prices, result.initial_cash)

    return {
        "final_value": result.final_value,
        "strategy_return_pct": strategy_return,
        "buy_and_hold_return_pct": benchmark_return,
        "max_drawdown_pct": max_drawdown_pct(portfolio),
        "outperformance_pct": strategy_return - benchmark_return,
        "per_ticker_returns_pct": per_ticker_returns_pct(result),
        "tickers": result.tickers,
    }


def print_summary(metrics: dict) -> None:
    tickers = ", ".join(metrics["tickers"])
    print(f"Tickers:               {tickers}")
    print(f"Final Portfolio Value: ${metrics['final_value']:.2f}")
    print(f"Strategy Return:       {metrics['strategy_return_pct']:.2f}%")
    print(f"Buy & Hold Return:     {metrics['buy_and_hold_return_pct']:.2f}%")
    print(f"Outperformance:        {metrics['outperformance_pct']:.2f}%")
    print(f"Max Drawdown:          {metrics['max_drawdown_pct']:.2f}%")
    print("Per-ticker returns:")
    for ticker, ret in metrics["per_ticker_returns_pct"].items():
        print(f"  {ticker:6s} {ret:+.2f}%")
