import unittest
from unittest.mock import Mock
from tiingo_history import TiingoHistoryProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        return None
    def json(self):
        return self.payload


class TestTiingoHistoryProvider(unittest.TestCase):
    def test_forex_historical_candles_normalize(self):
        session = Mock()
        session.headers = {}
        session.get.return_value = FakeResponse([{
            "date": "2026-12-30T10:00:00Z",
            "open": 1.1, "high": 1.2, "low": 1.0, "close": 1.15
        }])
        provider = TiingoHistoryProvider("test-token", session)
        candles = provider.get_candles(
            "EURUSD", "FOREX", "15min", "2026-12-01", "2026-12-30"
        )
        self.assertEqual(candles[0]["close"], 1.15)
        self.assertIn("/tiingo/fx/eurusd/prices", session.get.call_args.args[0])

    def test_crypto_price_data_list_normalizes(self):
        session = Mock()
        session.headers = {}
        session.get.return_value = FakeResponse([{
            "ticker": "btcusd",
            "priceData": [{
                "date": "2026-12-30T10:00:00Z",
                "open": 90000, "high": 91000, "low": 89000,
                "close": 90500, "volume": 10
            }]
        }])
        provider = TiingoHistoryProvider("test-token", session)
        candles = provider.get_candles(
            "BTCUSD", "CRYPTO", "1hour", "2026-12-01", "2026-12-30"
        )
        self.assertEqual(candles[0]["close"], 90500)

    def test_missing_key_is_blocked(self):
        provider = TiingoHistoryProvider(api_key="")
        with self.assertRaises(ValueError):
            provider.get_candles("EURUSD", "FOREX")

    def test_unsupported_market_or_interval_is_blocked(self):
        provider = TiingoHistoryProvider("test-token", Mock())
        with self.assertRaises(ValueError):
            provider.get_candles("EURUSD", "OPTIONS")
        with self.assertRaises(ValueError):
            provider.get_candles("EURUSD", "FOREX", "2min")


if __name__ == "__main__":
    unittest.main()
