import unittest
from unittest.mock import patch

import pandas as pd

from data import download_prices


class PriceDownloadTests(unittest.TestCase):
    @patch("data.download.yf.download")
    def test_download_uses_explicit_auto_adjust_setting(self, download) -> None:
        download.return_value = pd.DataFrame(
            {"Close": [100.0]},
            index=pd.date_range("2024-01-01", periods=1),
        )

        result = download_prices("AAPL", "2024-01-01", "2024-01-02", auto_adjust=True)

        download.assert_called_once_with(
            "AAPL",
            start="2024-01-01",
            end="2024-01-02",
            progress=False,
            auto_adjust=True,
        )
        self.assertEqual(result["Close"].iloc[0], 100.0)

    @patch("data.download.yf.download")
    def test_download_can_request_unadjusted_prices(self, download) -> None:
        download.return_value = pd.DataFrame(
            {"Close": [100.0]},
            index=pd.date_range("2024-01-01", periods=1),
        )

        download_prices("AAPL", "2024-01-01", "2024-01-02", auto_adjust=False)

        self.assertIs(download.call_args.kwargs["auto_adjust"], False)


if __name__ == "__main__":
    unittest.main()
