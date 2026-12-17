import unittest

import pandas as pd

from strategies import golden_death_crossover, moving_average_crossover


class CrossoverStrategyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = pd.DataFrame(
            {"Close": [3.0, 2.0, 1.0, 2.0, 3.0, 2.0, 1.0]},
            index=pd.date_range("2024-01-01", periods=7),
        )

    def test_golden_and_death_crosses_create_persistent_targets(self) -> None:
        result = golden_death_crossover(self.data, fast=2, slow=3)

        self.assertEqual(result["Cross"].tolist(), [0, 0, 0, 0, 1, 0, -1])
        self.assertEqual(result["LS_Signal"].tolist(), [0, 0, 0, 0, 1, 1, -1])

    def test_long_short_strategy_recalculates_stale_averages(self) -> None:
        stale = self.data.assign(
            MA_2=100.0,
            MA_3=0.0,
            Signal=1,
        )

        result = golden_death_crossover(stale, fast=2, slow=3)

        self.assertEqual(result["Cross"].tolist(), [0, 0, 0, 0, 1, 0, -1])

    def test_long_short_strategy_validates_windows_even_with_existing_averages(self) -> None:
        stale = self.data.assign(MA_2=100.0, Signal=1)

        with self.assertRaisesRegex(ValueError, "fast window"):
            golden_death_crossover(stale, fast=2, slow=2)

    def test_crossover_windows_must_be_positive_integers(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive integers"):
            moving_average_crossover(self.data, fast=0, slow=3)

        with self.assertRaisesRegex(ValueError, "positive integers"):
            golden_death_crossover(self.data, fast=1.5, slow=3)

    def test_crossover_requires_fast_window_to_be_shorter(self) -> None:
        with self.assertRaisesRegex(ValueError, "fast window"):
            moving_average_crossover(self.data, fast=3, slow=2)


if __name__ == "__main__":
    unittest.main()
