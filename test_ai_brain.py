import unittest
from decimal import Decimal

from core.ai_brain import AIBrain
from agents.prices_agent import PricesAgent
from agents.research_agent import ResearchAgent
from agents.signals_agent import SignalsAgent
from agents.sizing_agent import SizingAgent
from agents.reports_agent import ReportsAgent
from orders_agent import OrdersAgent
from trade_agent import TradeAgent
from execution_agent import ExecutionAgent


class TestAIBrain(unittest.TestCase):
    def setUp(self):
        self.prices = PricesAgent()
        self.research = ResearchAgent()
        self.signals = SignalsAgent()
        self.sizing = SizingAgent()
        self.orders = OrdersAgent()
        self.trade = TradeAgent()
        self.execution = ExecutionAgent()
        self.brain = AIBrain(
            prices_agent=self.prices,
            research_agent=self.research,
            signals_agent=self.signals,
            sizing_agent=self.sizing,
            orders_agent=self.orders,
            trade_agent=self.trade,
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

    def test_approved_demo_analysis_prepares_but_does_not_execute_order(self):
        self.seed_market()
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertEqual(result["decision"], "BUY")
        self.assertTrue(result["approved"])
        self.assertFalse(result["execution_enabled"])
        self.assertIsNotNone(result["order_request"])
        self.assertEqual(len(self.orders.get_requests()), 1)
        self.assertEqual(self.execution.get_orders("DEMO"), [])
        self.assertEqual(self.trade.get_open_trades("DEMO"), [])

    def test_missing_market_data_returns_hold(self):
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(result["approved"])
        self.assertIn("Market price is not available.", result["reasons"])
        self.assertEqual(self.orders.get_requests(), [])

    def test_real_mode_is_blocked(self):
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "REAL")
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(result["approved"])
        self.assertFalse(result["real_trading_enabled"])
        self.assertEqual(self.execution.get_orders("REAL"), [])
        self.assertEqual(self.orders.get_requests(), [])

    def test_invalid_market_is_rejected(self):
        with self.assertRaises(ValueError):
            self.brain.analyze_market("BTCUSD", "OPTIONS", "DEMO")

    def test_latest_decision_is_available(self):
        self.seed_market()
        self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertIsNotNone(self.brain.get_latest_decision())
        self.assertEqual(len(self.brain.get_decisions()), 1)

    def test_all_seven_agents_are_reported(self):
        names = [item["agent"] for item in self.brain.get_agent_statuses()]
        self.assertEqual(len(names), 7)
        self.assertEqual(
            names,
            [
                "Prices Agent",
                "Research Agent",
                "Signals Agent",
                "Sizing Agent",
                "Orders Agent",
                "Trade Agent",
                "Reports Agent",
            ],
        )

    def test_orders_agent_rejection_clears_approval(self):
        self.seed_market()
        self.orders.prepare_order = lambda decision: (_ for _ in ()).throw(
            ValueError("test rejection")
        )
        result = self.brain.analyze_market("BTCUSD", "CRYPTO", "DEMO")
        self.assertFalse(result["approved"])
        self.assertIsNone(result["order_request"])
        self.assertTrue(any("Orders Agent rejected" in reason for reason in result["reasons"]))


    def test_forex_buy_signal_prepares_demo_paper_order_without_execution(self):
        self.prices.process_price(
            "EURUSD", "FOREX", Decimal("1.06088"), Decimal("1.06093"), "TEST",
        )
        self.research.analyze(
            "EURUSD", "FOREX", trend="BULLISH", sentiment="POSITIVE",
        )
        self.signals.generate_signal(
            "EURUSD", "FOREX", "BUY", Decimal("1.060905"),
            stop_loss=Decimal("1.059905"),
            take_profit=Decimal("1.062905"),
            confidence=70,
            reason="Regression test: operator-provided DEMO BUY",
        )

        result = self.brain.analyze_market("EURUSD", "FOREX", "DEMO")

        self.assertEqual(result["decision"], "BUY")
        self.assertTrue(result["approved"])
        self.assertTrue(result["risk_approved"])
        self.assertIsNotNone(result["order_request"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["real_trading_enabled"])
        self.assertEqual(len(self.orders.get_requests()), 1)
        self.assertEqual(self.execution.get_orders("DEMO"), [])


if __name__ == "__main__":
    unittest.main()
