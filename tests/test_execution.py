import unittest

import pandas as pd

from engine import run_backtest, run_long_short_backtest


class ExecutionBehaviorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = pd.DataFrame(
            {
                "Open": [10.0, 20.0, 30.0],
                "Close": [10.0, 21.0, 29.0],
                "Signal": [1, -1, 0],
            },
            index=pd.date_range("2024-01-01", periods=3),
        )

    def test_close_signal_fills_at_next_open_with_costs(self) -> None:
        result = run_backtest(
            self.data,
            initial_cash=1_000,
            execution="next_open",
            commission_rate=0.01,
            slippage_bps=100,
        )

        shares = 1_000 / (20.2 * 1.01)
        expected_buy_fee = shares * 20.2 * 0.01
        expected_sell_fee = shares * 29.7 * 0.01

        self.assertEqual(result["Exec_Signal"].tolist(), [0, 1, -1])
        self.assertEqual(result["Trade"].tolist(), [0, 1, -1])
        self.assertAlmostEqual(result["Fill_Base"].iloc[1], 20.0)
        self.assertAlmostEqual(result["Fill_Price"].iloc[1], 20.2)
        self.assertAlmostEqual(result["Fill_Price"].iloc[2], 29.7)
        self.assertAlmostEqual(result["Shares"].iloc[1], shares)
        self.assertAlmostEqual(result["Fee"].iloc[1], expected_buy_fee)
        self.assertAlmostEqual(result["Fee"].iloc[2], expected_sell_fee)
        self.assertAlmostEqual(result["Portfolio_Value"].iloc[-1], shares * 29.7 * 0.99)
        self.assertAlmostEqual(result["Cash"].iloc[-1], result["Portfolio_Value"].iloc[-1])

    def test_same_close_mode_fills_on_the_signal_bar_close(self) -> None:
        result = run_backtest(
            self.data,
            initial_cash=1_000,
            execution="same_close",
            commission_rate=0,
            slippage_bps=0,
        )

        self.assertEqual(result["Exec_Signal"].tolist(), [1, -1, 0])
        self.assertEqual(result["Fill_Price"].iloc[0], 10.0)
        self.assertEqual(result["Fill_Price"].iloc[1], 21.0)

    def test_long_short_reversal_records_both_fills_and_short_borrow(self) -> None:
        data = pd.DataFrame(
            {
                "Open": [10.0, 11.0, 12.0, 13.0, 14.0],
                "Close": [10.0, 11.0, 12.0, 13.0, 14.0],
                "LS_Signal": [1, -1, -1, 1, 1],
            },
            index=pd.date_range("2024-01-01", periods=5),
        )

        result = run_long_short_backtest(
            data,
            initial_cash=1_000,
            commission_rate=0,
            slippage_bps=0,
            borrow_rate=0.252,
        )
        fills = result.attrs["fills"]

        self.assertEqual(
            fills["action"].tolist(),
            ["open_long", "close_long", "open_short", "close_short", "open_long"],
        )
        self.assertAlmostEqual(
            result["Borrow_Cost"].iloc[2],
            abs(result["Shares"].iloc[2]) * result["Close"].iloc[2] * 0.252 / 252,
        )
        self.assertGreater(result["Cash"].iloc[2], 1_000)
        self.assertAlmostEqual(
            result["Portfolio_Value"].iloc[2],
            result["Cash"].iloc[2] + result["Shares"].iloc[2] * result["Close"].iloc[2],
        )

    def test_next_open_requires_open_column(self) -> None:
        with self.assertRaisesRegex(ValueError, "Open"):
            run_backtest(
                self.data.drop(columns="Open"),
                initial_cash=1_000,
                execution="next_open",
            )


if __name__ == "__main__":
    unittest.main()
