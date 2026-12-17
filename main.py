"""Run and compare the available moving-average backtest strategies."""

from analytics import (
    build_ledger,
    comparison_table,
    performance_stats,
    print_comparison,
    print_ledger,
    print_report,
)
from charts import plot_portfolio, plot_price_and_averages
from data import download_prices, save_prices
from engine import run_backtest, run_buy_and_hold, run_long_short_backtest
from strategies import golden_death_crossover, moving_average_crossover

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
auto_adjust_prices = True


def main() -> None:
    prices = download_prices(ticker, start, end, auto_adjust=auto_adjust_prices)
    save_prices(prices, f"data/{ticker.lower()}.csv")

    signaled = moving_average_crossover(prices, fast=fast, slow=slow)
    long_signaled = golden_death_crossover(signaled, fast=fast, slow=slow)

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
    buy_hold = run_buy_and_hold(
        prices,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )
    long_short = run_long_short_backtest(
        long_signaled,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )

    result["Naive_Portfolio_Value"] = naive["Portfolio_Value"]
    result["Buy_Hold_Portfolio_Value"] = buy_hold["Portfolio_Value"]

    print_report(
        performance_stats(
            result,
            initial_cash,
            execution="next_open",
            commission_rate=commission_rate,
            slippage_bps=slippage_bps,
        ),
        title="Long-only moving average (realistic)",
    )
    print()
    print_report(
        performance_stats(
            buy_hold,
            initial_cash,
            execution="next_open",
            commission_rate=commission_rate,
            slippage_bps=slippage_bps,
        ),
        title="Buy and hold benchmark",
    )
    print()
    print_report(
        performance_stats(
            long_short,
            initial_cash,
            execution="next_open",
            commission_rate=commission_rate,
            slippage_bps=slippage_bps,
        ),
        title="Long-short moving average",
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

    long_only_ledger = build_ledger(result)
    long_short_ledger = build_ledger(long_short)
    print()
    print_ledger(long_only_ledger, title="Long-only trade ledger")
    print()
    print_ledger(long_short_ledger, title="Long-short trade ledger")

    long_only_stats = performance_stats(
        result,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )
    buy_hold_stats = performance_stats(
        buy_hold,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )
    long_short_stats = performance_stats(
        long_short,
        initial_cash,
        execution="next_open",
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )
    for stats, ledger in (
        (long_only_stats, long_only_ledger),
        (long_short_stats, long_short_ledger),
    ):
        stats.update(ledger.stats)

    print()
    print_comparison(
        comparison_table(
            {
                "Long-only MA": long_only_stats,
                "Buy and hold": buy_hold_stats,
                "Long-short MA": long_short_stats,
            }
        )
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
        compare_col="Buy_Hold_Portfolio_Value",
        compare_label="Buy and hold",
    )


if __name__ == "__main__":
    main()
