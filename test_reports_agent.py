
import unittest
from decimal import Decimal

from execution_agent import ExecutionAgent
from agents.reports_agent import ReportsAgent


class TestReportsAgent(unittest.TestCase):

    def setUp(self):
        self.execution = ExecutionAgent(
            demo_balance=Decimal("10000")
        )
        self.reports = ReportsAgent()

    def test_empty_demo_report(self):
        report = self.reports.generate_report(self.execution)

        self.assertEqual(report["account_mode"], "DEMO")
        self.assertEqual(report["balance"], "10000")
        self.assertEqual(report["open_positions"], 0)
        self.assertEqual(report["total_orders"], 0)

    def test_open_position_equity(self):
        self.execution.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "OPEN", "2", "100"
        )

        report = self.reports.generate_report(
            self.execution,
            market_prices={"BTCUSD": "110"}
        )

        self.assertEqual(report["balance"], "9800")
        self.assertEqual(report["reserved_collateral"], "200")
        self.assertEqual(report["unrealized_pnl"], "20")
        self.assertEqual(report["equity"], "1020" if False else "10020")

    def test_closed_trade_profit(self):
        self.execution.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "OPEN", "2", "100"
        )
        self.execution.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "CLOSE", "2", "110"
        )

        report = self.reports.generate_report(self.execution)

        self.assertEqual(report["realized_pnl"], "20")
        self.assertEqual(report["winning_orders"], 1)
        self.assertEqual(report["closed_orders"], 1)

    def test_missing_market_price(self):
        self.execution.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "OPEN", "1", "100"
        )

        report = self.reports.generate_report(self.execution)

        self.assertIsNone(report["unrealized_pnl"])
        self.assertFalse(report["unrealized_pnl_complete"])

    def test_real_and_demo_reports_are_separate(self):
        demo_report = self.reports.generate_report(
            self.execution, "DEMO"
        )
        real_report = self.reports.generate_report(
            self.execution, "REAL"
        )

        self.assertEqual(demo_report["account_mode"], "DEMO")
        self.assertEqual(real_report["account_mode"], "REAL")
        self.assertEqual(real_report["balance"], "0")


if __name__ == "__main__":
    unittest.main()
    
