# quant-backtester

Quantitative finance project: a small backtesting framework for systematic trading research.

Start with `main.py`. Activate the virtualenv first:

```bash
source venv/bin/activate
python3 main.py
```

The default run compares:

- a realistic next-open, long-only moving-average strategy;
- a buy-and-hold benchmark;
- a realistic next-open, long/short moving-average strategy;
- a same-close, zero-cost comparison that is kept for look-ahead detection.

It prints performance summaries and completed trade ledgers, then saves
the price/average, portfolio, and benchmark charts in `charts/`.

Price downloads explicitly use Yahoo Finance's auto-adjusted OHLC data by
default (`auto_adjust=True` in `main.py`). Set `auto_adjust_prices` to
`False` to request unadjusted prices. This setting affects both the moving
average inputs and modeled fill prices; the backtest does not separately
model dividend cash flows.
