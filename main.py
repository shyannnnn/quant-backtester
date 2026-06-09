from analytics.metrics import print_summary, summarize
from charts.plotter import plot_per_ticker_values, plot_portfolio, plot_price_and_mas
from data.loader import download_panel
from engine.backtest import run_backtest
from strategies.ma_crossover import generate_signals

TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]
START = "2020-01-01"
END = "2026-01-01"
INITIAL_CASH = 10_000
FAST_MA = 10
SLOW_MA = 50


def main() -> None:
    prices = download_panel(
        TICKERS,
        start=START,
        end=END,
        save_dir="data",
    )

    signals = generate_signals(prices, fast=FAST_MA, slow=SLOW_MA)
    result = run_backtest(prices, signals, initial_cash=INITIAL_CASH)

    metrics = summarize(result)
    print_summary(metrics)

    plot_portfolio(
        result.portfolio,
        save_path="charts/portfolio.png",
    )
    plot_per_ticker_values(
        result,
        save_path="charts/per_ticker.png",
    )
    # Optional: price + MA chart for the first ticker only
    plot_price_and_mas(
        prices[TICKERS[0]],
        ticker=TICKERS[0],
        fast=FAST_MA,
        slow=SLOW_MA,
        save_path=f"charts/{TICKERS[0].lower()}_price_mas.png",
    )


if __name__ == "__main__":
    main()
