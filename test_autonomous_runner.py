import unittest
from datetime import datetime, timezone
from decimal import Decimal

from autonomous_runner import AutonomousRunner
from core.ai_brain import AIBrain
from execution_agent import ExecutionAgent


class FakeHistory:
    def __init__(self):
        self.calls = []

    def get_candles(self, symbol, market, resample_freq):
        self.calls.append((symbol, market, resample_freq))
        return [{"date": "2026-01-01T00:00:00Z", "open": "100",
                 "high": "101", "low": "99", "close": "100", "volume": "10"}]


class FakeMarketData:
    def get_crypto_price(self, symbol):
        return {
            "symbol": symbol, "market": "CRYPTO", "bid": None, "ask": None,
            "last_price": Decimal("100"), "price_type": "LAST_PRICE",
            "timestamp": datetime.now(timezone.utc), "source": "TEST",
        }


class FakeStrategySignal:
    action = "HOLD"
    confidence = 0
    entry_price = None
    stop_loss = None
    take_profit = None
    trend = "SIDEWAYS"
    reason = "Test strategy returned HOLD."
    atr = None


class FakeStrategy:
    def analyze(self, trend_rows, entry_rows):
        return FakeStrategySignal()


class TestAutonomousRunner(unittest.TestCase):
    def test_fetches_both_timeframes_and_routes_hold_through_brain(self):
        brain = AIBrain(execution_agent=ExecutionAgent())
        history = FakeHistory()
        runner = AutonomousRunner(
            brain=brain,
            history_provider=history,
            market_data_provider=FakeMarketData(),
            strategy=FakeStrategy(),
        )

        result = runner.run_symbol("BTCUSD", "CRYPTO")

        self.assertEqual(
            history.calls,
            [
                ("BTCUSD", "CRYPTO", "1hour"),
                ("BTCUSD", "CRYPTO", "15min"),
            ],
        )
        self.assertEqual(result["strategy"]["action"], "HOLD")
        self.assertEqual(result["brain_decision"]["decision"], "HOLD")
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["real_trading_enabled"])
        self.assertEqual(brain.execution_agent.get_orders("DEMO"), [])
        self.assertEqual(brain.orders_agent.get_requests(), [])

    def test_rejects_unsupported_market_before_fetching(self):
        runner = AutonomousRunner(
            brain=AIBrain(),
            history_provider=FakeHistory(),
            market_data_provider=FakeMarketData(),
            strategy=FakeStrategy(),
        )
        with self.assertRaises(ValueError):
            runner.run_symbol("BTCUSD", "OPTIONS")


if __name__ == "__main__":
    unittest.main()
