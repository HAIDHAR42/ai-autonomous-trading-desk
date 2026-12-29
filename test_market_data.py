
import unittest
from decimal import Decimal
from unittest.mock import Mock

from market_data import MarketDataProvider


class TestMarketDataProvider(unittest.TestCase):

    def setUp(self):
        self.provider = MarketDataProvider(api_key="test_key")

    def test_provider_status(self):
        status = self.provider.get_status()

        self.assertEqual(
            status["provider"],
            "Tiingo Market Data Provider"
        )
        self.assertTrue(status["configured"])

    def test_missing_api_key(self):
        provider = MarketDataProvider(api_key="")

        with self.assertRaises(ValueError):
            provider.get_crypto_price("btcusd")

    def test_valid_price(self):
        price = self.provider.validate_price("100.50")

        self.assertEqual(price, Decimal("100.50"))

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            self.provider.validate_price("-10")

    def test_zero_price(self):
        with self.assertRaises(ValueError):
            self.provider.validate_price("0")

    def test_crypto_price_request(self):
        response = Mock()
        response.json.return_value = [{"ticker": "btcusd"}]
        response.raise_for_status.return_value = None

        self.provider.session.get = Mock(return_value=response)

        result = self.provider.get_crypto_price("btcusd")

        self.assertEqual(result[0]["ticker"], "btcusd")

    def test_forex_price_request(self):
        response = Mock()
        response.json.return_value = [{"ticker": "eurusd"}]
        response.raise_for_status.return_value = None

        self.provider.session.get = Mock(return_value=response)

        result = self.provider.get_forex_price("EURUSD")

        self.assertEqual(result[0]["ticker"], "eurusd")
        self.provider.session.get.assert_called_once()
        self.assertIn(
            "/tiingo/fx/eurusd/top",
            self.provider.session.get.call_args[0][0]
        )


if __name__ == "__main__":
    unittest.main()
