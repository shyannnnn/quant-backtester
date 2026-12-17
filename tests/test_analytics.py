import math
import unittest

import pandas as pd

from analytics import build_ledger, performance_stats
from engine import run_backtest


class AnalyticsReliabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = pd.DataFrame(
            {
                "Open": [10.0, 20.0, 30.0],
                "Close": [10.0, 21.0, 29.0],
                "Signal": [1, -1, 0],
            },
            index=pd.date_range("2024-01-01", periods=3),
        )

    def test_cagr_uses_elapsed_dates_and_order_counts_use_fill_records(self) -> None:
        equity = pd.DataFrame(
            {"Portfolio_Value": [100.0, 110.0]},
            index=pd.to_datetime(["2020-01-01", "2021-01-01"]),
        )
        equity.attrs["fills"] = pd.DataFrame(
            {
                "action": ["open_long", "close_long", "open_short", "close_short", "open_long"],
            }
        )

        stats = performance_stats(equity, initial_cash=100.0)

        elapsed_years = 366 / 365.2425
        self.assertAlmostEqual(stats["cagr"], 1.1 ** (1 / elapsed_years) - 1)
        self.assertEqual(stats["n_buys"], 3)
        self.assertEqual(stats["n_sells"], 2)

    def test_empty_equity_curve_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "at least one"):
            performance_stats(pd.DataFrame({"Portfolio_Value": []}), initial_cash=100)

    def test_ledger_round_trip_pnl_reconciles_to_final_equity(self) -> None:
        daily = run_backtest(
            self.data,
            initial_cash=1_000,
            commission_rate=0.01,
            slippage_bps=100,
        )

        ledger = build_ledger(daily)

        self.assertEqual(len(ledger.trades), 1)
        self.assertAlmostEqual(
            ledger.stats["realised_pnl"],
            daily["Portfolio_Value"].iloc[-1] - 1_000,
        )

    def test_ledger_requires_recorded_fills_instead_of_fabricating_them(self) -> None:
        daily = run_backtest(self.data, initial_cash=1_000)
        daily.attrs.pop("fills")

        with self.assertRaisesRegex(ValueError, "recorded fill metadata"):
            build_ledger(daily)

    def test_ledger_rejects_a_close_without_an_open_fill(self) -> None:
        daily = run_backtest(self.data, initial_cash=1_000)
        daily.attrs["fills"] = pd.DataFrame(
            [
                {
                    "date": self.data.index[0],
                    "action": "close_long",
                    "shares": 1.0,
                    "fill_price": 10.0,
                    "commission": 0.0,
                    "slippage": 0.0,
                }
            ]
        )

        with self.assertRaisesRegex(ValueError, "no matching open position"):
            build_ledger(daily)

    def test_open_position_unrealised_pnl_includes_entry_commission(self) -> None:
        data = self.data.iloc[:2].copy()
        data["Signal"] = [1, 1]
        daily = run_backtest(data, initial_cash=1_000, commission_rate=0.01)

        ledger = build_ledger(daily)

        self.assertIsNotNone(ledger.open_position)
        position = ledger.open_position
        self.assertAlmostEqual(
            position["net_unrealised"],
            position["gross_unrealised"] - position["commission_paid"],
        )
        self.assertFalse(math.isnan(position["net_unrealised"]))


if __name__ == "__main__":
    unittest.main()
