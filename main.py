"""Run one moving-average crossover backtest.

Signals are formed from daily closes. The default book trades the next
open, with commission and slippage. A same-close zero-cost run is printed
only as a comparison against the old look-ahead fill.
"""

from analytics import performance_stats, print_report
from charts import plot_portfolio, plot_price_and_averages
from data import download_prices, save_prices
from engine import run_backtest
from strategies import moving_average_crossover

# CONFIG
ticker = "AAPL"
start = "2020-01-01"
end = "2024-01-01"
initial_cash = 10_000
fast = 10
slow = 50
# 10 bps of notional per fill, plus 5 bps of adverse slippage vs the open.
commission_rate = 0.001
slippage_bps = 5.0

prices = download_prices(ticker, start, end)
save_prices(prices, f"data/{ticker.lower()}.csv")

signaled = moving_average_crossover(prices, fast=fast, slow=slow)

naive = run_backtest(
    signaled,
    initial_cash,
    execution="same_close",
    commission_rate=0.0,
    slippage_bps=0.0,
)
result = run_backtest(
    signaled,
    initial_cash,
    execution="next_open",
    commission_rate=commission_rate,
    slippage_bps=slippage_bps,
)
result["Naive_Portfolio_Value"] = naive["Portfolio_Value"]

print_report(
    performance_stats(
        result,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    ),
    title="Realistic execution",
)
print()
print_report(
    performance_stats(
        naive,
        initial_cash,
        execution="same_close",
        commission_rate=0.0,
        slippage_bps=0.0,
    ),
    title="Look-ahead comparison (same-close, no costs)",
)

plot_price_and_averages(
    result,
    ticker,
    fast=fast,
    slow=slow,
    save_path=f"charts/{ticker.lower()}_price_mas.png",
)
plot_portfolio(
    result,
    save_path="charts/portfolio.png",
    compare_col="Naive_Portfolio_Value",
    compare_label="Same-close fill (no costs)",
)
