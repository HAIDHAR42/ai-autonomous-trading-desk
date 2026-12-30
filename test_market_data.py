import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock

from market_data import MarketDataProvider


class TestMarketDataProvider(unittest.TestCase):
    def setUp(self):
        self.provider = MarketDataProvider(api_key="test_key")
        self.quote = {
            "ticker": "btcusd",
            "priceData": {
                "date": "2026-12-29T10:00:00+00:00",
                "close": 90000.65,
                "open": 89900.0,
                "high": 90100.0,
                "low": 89800.0,
                "volume": 1.0,
            },
        }

    def mock_response(self, data):
        response = Mock()
        response.json.return_value = data
        response.raise_for_status.return_value = None
        self.provider.session.get = Mock(return_value=response)

    def test_provider_status(self):
        status = self.provider.get_status()
        self.assertEqual(status["provider"], "Tiingo Market Data Provider")
        self.assertTrue(status["configured"])

    def test_missing_api_key(self):
        provider = MarketDataProvider(api_key="")
        with self.assertRaisesRegex(ValueError, "TIINGO_API_KEY"):
            provider.get_crypto_price("btcusd")

    def test_valid_price(self):
        self.assertEqual(
            self.provider.validate_price("100.50"), Decimal("100.50")
        )

    def test_invalid_prices(self):
        for value in ("-10", "0", "NaN", "Infinity", "bad"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.provider.validate_price(value)

    def test_crypto_quote_is_normalized(self):
        self.mock_response([self.quote])
        result = self.provider.get_crypto_price("BTCUSD")
        self.assertEqual(result["symbol"], "BTCUSD")
        self.assertEqual(result["market"], "CRYPTO")
        self.assertIsNone(result["bid"])
        self.assertIsNone(result["ask"])
        self.assertEqual(result["last_price"], Decimal("90000.65"))
        self.assertEqual(result["price_type"], "LAST_PRICE")
        self.assertEqual(result["timestamp"], datetime(
            2026, 12, 29, 10, 0, tzinfo=timezone.utc
        ))
        self.assertEqual(result["source"], "Tiingo Market Data Provider")
        self.provider.session.get.assert_called_once()
        self.assertIn(
            "/tiingo/crypto/prices",
            self.provider.session.get.call_args[0][0]
        )
        self.assertEqual(
            self.provider.session.get.call_args.kwargs["params"],
            {"tickers": "btcusd"}
        )

    def test_forex_quote_is_normalized(self):
        self.mock_response([{
            "ticker": "eurusd",
            "quoteTimestamp": "2026-12-29T10:01:00Z",
            "bidPrice": 1.04,
            "askPrice": 1.041,
        }])
        result = self.provider.get_forex_price("EURUSD")
        self.assertEqual(result["symbol"], "EURUSD")
        self.assertEqual(result["market"], "FOREX")
        self.assertEqual(result["bid"], Decimal("1.04"))
        self.assertEqual(result["ask"], Decimal("1.041"))
        self.assertIn(
            "/tiingo/fx/eurusd/top",
            self.provider.session.get.call_args[0][0]
        )

    def test_empty_response_rejected(self):
        self.mock_response([])
        with self.assertRaises(ValueError):
            self.provider.get_crypto_price("btcusd")

    def test_missing_bid_or_ask_rejected(self):
        self.mock_response([{
            "quoteTimestamp": "2026-12-29T10:00:00Z",
            "bidPrice": 1.0,
        }])
        with self.assertRaises(ValueError):
            self.provider.get_forex_price("eurusd")

    def test_crossed_market_rejected(self):
        self.mock_response([{
            "quoteTimestamp": "2026-12-29T10:00:00Z",
            "bidPrice": 1.2,
            "askPrice": 1.1,
        }])
        with self.assertRaises(ValueError):
            self.provider.get_forex_price("eurusd")

    def test_invalid_timestamp_rejected(self):
        self.mock_response([{
            "quoteTimestamp": "not-a-time",
            "bidPrice": 1.0,
            "askPrice": 1.1,
        }])
        with self.assertRaises(ValueError):
            self.provider.get_forex_price("eurusd")

    def test_naive_timestamp_rejected(self):
        self.mock_response([{
            "quoteTimestamp": "2026-12-29T10:00:00",
            "bidPrice": 1.0,
            "askPrice": 1.1,
        }])
        with self.assertRaises(ValueError):
            self.provider.get_forex_price("eurusd")


if __name__ == "__main__":
    unittest.main()
