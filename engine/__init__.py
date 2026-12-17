"""Backtest engine: turn signals into a portfolio equity curve."""

from engine.backtest import run_backtest
from engine.buy_hold import run_buy_and_hold
from engine.long_short import run_long_short_backtest

__all__ = ["run_backtest", "run_buy_and_hold", "run_long_short_backtest"]
