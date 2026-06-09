from dataclasses import dataclass, field

import pandas as pd


@dataclass
class BacktestResult:
    prices: pd.DataFrame
    signals: pd.DataFrame
    portfolio: pd.DataFrame
    initial_cash: float
    final_value: float
    tickers: list[str] = field(default_factory=list)
    portfolio_col: str = "Portfolio_Value"


def run_backtest(
    prices: pd.DataFrame,
    signals: pd.DataFrame,
    initial_cash: float = 10_000,
) -> BacktestResult:
    """
    Simulate equal-capital sleeves: each ticker gets initial_cash / N.

    Per ticker: all-in when signal is 1, all-out when signal is -1.
    Total portfolio value is the sum across tickers each day.
    """
    tickers = list(prices.columns)
    n_tickers = len(tickers)
    cash_per_ticker = initial_cash / n_tickers

    cash = {ticker: cash_per_ticker for ticker in tickers}
    shares = {ticker: 0.0 for ticker in tickers}

    portfolio_rows = []

    for i in range(len(prices)):
        row = {}

        for ticker in tickers:
            signal = signals[ticker].iloc[i]
            price = prices[ticker].iloc[i]

            if signal == 1 and cash[ticker] > 0 and not pd.isna(price):
                shares[ticker] = cash[ticker] / price
                cash[ticker] = 0
            elif signal == -1 and shares[ticker] > 0:
                cash[ticker] = shares[ticker] * price
                shares[ticker] = 0

            row[ticker] = cash[ticker] + shares[ticker] * price

        row["Portfolio_Value"] = sum(row[ticker] for ticker in tickers)
        portfolio_rows.append(row)

    portfolio = pd.DataFrame(portfolio_rows, index=prices.index)

    return BacktestResult(
        prices=prices,
        signals=signals,
        portfolio=portfolio,
        initial_cash=initial_cash,
        final_value=portfolio["Portfolio_Value"].iloc[-1],
        tickers=tickers,
    )
