
import unittest
from decimal import Decimal
from datetime import datetime

from agents.prices_agent import PricesAgent


class TestPricesAgent(unittest.TestCase):

    def setUp(self):
        self.agent = PricesAgent()

    def test_process_crypto_price(self):
        price = self.agent.process_price(
            "btcusd", "CRYPTO", "100", "101", "Tiingo"
        )
        self.assertEqual(price.symbol, "BTCUSD")
        self.assertEqual(price.market, "CRYPTO")
        self.assertEqual(price.bid, Decimal("100"))
        self.assertEqual(price.ask, Decimal("101"))

    def test_process_forex_price(self):
        price = self.agent.process_price(
            "eurusd", "FOREX", "1.10", "1.11", "Tiingo"
        )
        self.assertEqual(price.symbol, "EURUSD")
        self.assertEqual(price.market, "FOREX")

    def test_spread_calculation(self):
        price = self.agent.process_price(
            "BTCUSD", "CRYPTO", "100", "102", "Tiingo"
        )
        self.assertEqual(price.spread, Decimal("2"))

    def test_get_price(self):
        self.agent.process_price(
            "BTCUSD", "CRYPTO", "100", "101", "Tiingo"
        )
        price = self.agent.get_price("BTCUSD", "CRYPTO")
        self.assertEqual(price.bid, Decimal("100"))

    def test_crypto_forex_separation(self):
        self.agent.process_price(
            "BTCUSD", "CRYPTO", "100", "101", "Tiingo"
        )
        self.agent.process_price(
            "BTCUSD", "FOREX", "200", "201", "Test"
        )

        self.assertEqual(
            self.agent.get_price("BTCUSD", "CRYPTO").bid,
            Decimal("100")
        )
        self.assertEqual(
            self.agent.get_price("BTCUSD", "FOREX").bid,
            Decimal("200")
        )

    def test_invalid_market(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "STOCK", "100", "101", "Tiingo"
            )

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "CRYPTO", "-10", "101", "Tiingo"
            )

    def test_nan_price(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "CRYPTO", "NaN", "101", "Tiingo"
            )

    def test_ask_lower_than_bid(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "CRYPTO", "105", "100", "Tiingo"
            )

    def test_missing_symbol(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "", "CRYPTO", "100", "101", "Tiingo"
            )

    def test_missing_source(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "CRYPTO", "100", "101", ""
            )

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            self.agent.process_price(
                "BTCUSD", "CRYPTO", "100", "101",
                "Tiingo", timestamp=datetime.now()
            )

    def test_get_all_prices(self):
        self.agent.process_price(
            "BTCUSD", "CRYPTO", "100", "101", "Tiingo"
        )
        prices = self.agent.get_all_prices()

        self.assertEqual(len(prices), 1)
        self.assertIn("CRYPTO:BTCUSD", prices)


if __name__ == "__main__":
    unittest.main()
  
