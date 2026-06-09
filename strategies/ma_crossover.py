import pandas as pd


def generate_signals(
    prices: pd.DataFrame,
    fast: int = 10,
    slow: int = 50,
) -> pd.DataFrame:
    """
    Moving-average crossover signals for one or many tickers.

    Columns match `prices`. Values:
      1  = fast MA above slow MA (bullish)
     -1  = fast MA below slow MA (bearish)
      0  = equal or not enough history
    """
    signals = pd.DataFrame(0, index=prices.index, columns=prices.columns)

    for ticker in prices.columns:
        fast_ma = prices[ticker].rolling(window=fast).mean()
        slow_ma = prices[ticker].rolling(window=slow).mean()
        signals.loc[fast_ma > slow_ma, ticker] = 1
        signals.loc[fast_ma < slow_ma, ticker] = -1

    return signals
