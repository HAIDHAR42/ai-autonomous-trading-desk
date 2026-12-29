import unittest
from decimal import Decimal

from core.ai_brain import AIBrain
from agents.prices_agent import PricesAgent
from agents.research_agent import ResearchAgent
from agents.signals_agent import SignalsAgent
from agents.sizing_agent import SizingAgent
from agents.reports_agent import ReportsAgent
from execution_agent import ExecutionAgent


class TestAIBrain(unittest.TestCase):

    def setUp(self):
        self.prices = PricesAgent()
        self.research = ResearchAgent()
        self.signals = SignalsAgent()
        self.sizing = SizingAgent()
        self.execution = ExecutionAgent()
        self.brain = AIBrain(
            prices_agent=self.prices,
            research_agent=self.research,
            signals_agent=self.signals,
            sizing_agent=self.sizing,
            reports_agent=ReportsAgent(),
            execution_agent=self.execution,
        )

    def seed_market(self):
        self.prices.process_price(
            "BTCUSD", "CRYPTO", Decimal("99"), Decimal("101"), "TEST",
        )
        self.research.analyze(
            "BTCUSD", "CRYPTO", trend="BULLISH", sentiment="POSITIVE",
        )
        self.signals.generate_signal(
            "BTCUSD", "CRYPTO", "BUY", "100",
            stop_loss="95", take_profit="110",
            confidence=80, reason="Test BUY signal",
        )

    def test_approved_demo_analysis_does_not_execute_order(self):
        self.seed_market()
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertEqual(result["decision"], "BUY")
        self.assertTrue(result["approved"])
        self.assertFalse(result["execution_enabled"])
        self.assertEqual(self.execution.get_orders("DEMO"), [])

    def test_missing_market_data_returns_hold(self):
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(result["approved"])
        self.assertIn("Market price is not available.", result["reasons"])

    def test_real_mode_is_blocked(self):
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "REAL")
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(result["approved"])
        self.assertFalse(result["real_trading_enabled"])
        self.assertEqual(self.execution.get_orders("REAL"), [])

    def test_invalid_market_is_rejected(self):
        with self.assertRaises(ValueError):
            self.brain.analyze_market("BTCUSD", "OPTIONS", "DEMO")

    def test_latest_decision_is_available(self):
        self.seed_market()
        self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertIsNotNone(self.brain.get_latest_decision())
        self.assertEqual(len(self.brain.get_decisions()), 1)


if __name__ == "__main__":
    unittest.main()
