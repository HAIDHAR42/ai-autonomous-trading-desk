import unittest
from datetime import datetime, timezone
from unittest.mock import Mock

from agents.prices_agent import PricesAgent
from market_data import MarketDataProvider


class TestTiingoPricesAgentIntegration(unittest.TestCase):
    def test_crypto_quote_flows_into_prices_agent(self):
        session = Mock()
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = [{
            "ticker": "btcusd",
            "quoteTimestamp": "2026-12-29T10:00:00Z",
            "bidPrice": 90000.1,
            "askPrice": 90001.2,
        }]
        session.get.return_value = response

        provider = MarketDataProvider(api_key="test_key", session=session)
        prices_agent = PricesAgent()

        quote = provider.get_crypto_price("BTCUSD")
        price = prices_agent.process_price(
            symbol=quote["symbol"],
            market=quote["market"],
            bid=quote["bid"],
            ask=quote["ask"],
            source=quote["source"],
            timestamp=quote["timestamp"],
        )

        self.assertEqual(
            prices_agent.get_price("BTCUSD", "CRYPTO"),
            price,
        )
        self.assertEqual(price.bid, quote["bid"])
        self.assertEqual(price.ask, quote["ask"])
        self.assertEqual(
            price.timestamp,
            datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(price.source, "Tiingo Market Data Provider")


if __name__ == "__main__":
    unittest.main()
